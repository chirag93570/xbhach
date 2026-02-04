import asyncio
import numpy as np
import logging
from typing import AsyncGenerator, Optional
import torch

logger = logging.getLogger(__name__)

class WhisperService:
    """
    Handles real-time speech-to-text using faster-whisper.
    Optimized for RTX 3060 12GB GPU.
    """
    
    def __init__(self, model_size: str = "large-v3", device: str = "cuda", compute_type: str = "float16"):
        """
        Initialize Whisper service.
        
        Args:
            model_size: Model size (tiny, base, small, medium, large-v3)
            device: "cuda" for GPU, "cpu" for CPU
            compute_type: "float16" for GPU, "int8" for CPU
        """
        self.model = None
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.is_initialized = False
        
        # Audio buffer settings
        self.sample_rate = 8000  # Telephony standard
        self.chunk_duration = 3.0  # Process every 3 seconds
        self.chunk_samples = int(self.sample_rate * self.chunk_duration)
        
    async def initialize(self):
        """Lazy initialization of the model."""
        if self.is_initialized:
            return
            
        try:
            from faster_whisper import WhisperModel
            
            logger.info(f"Initializing Whisper model: {self.model_size} on {self.device}")
            
            # Check GPU availability
            if self.device == "cuda" and not torch.cuda.is_available():
                logger.warning("CUDA not available, falling back to CPU")
                self.device = "cpu"
                self.compute_type = "int8"
            
            # Load model in a thread to avoid blocking
            loop = asyncio.get_event_loop()
            self.model = await loop.run_in_executor(
                None,
                lambda: WhisperModel(
                    self.model_size,
                    device=self.device,
                    compute_type=self.compute_type,
                    download_root="/app/backend/models"
                )
            )
            
            self.is_initialized = True
            logger.info("Whisper model initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Whisper: {e}")
            raise
    
    def pcm_to_float32(self, pcm_data: bytes) -> np.ndarray:
        """
        Convert PCM signed 16-bit audio to float32 numpy array.
        AudioSocket sends: Signed Linear 16-bit, 8kHz, Mono
        """
        # Convert bytes to int16 array
        audio_int16 = np.frombuffer(pcm_data, dtype=np.int16)
        
        # Normalize to [-1.0, 1.0]
        audio_float32 = audio_int16.astype(np.float32) / 32768.0
        
        return audio_float32
    
    async def transcribe_chunk(
        self,
        audio_data: bytes,
        language: str = "en",
        initial_prompt: Optional[str] = None
    ) -> AsyncGenerator[dict, None]:
        """
        Transcribe an audio chunk and yield segments.
        
        Args:
            audio_data: Raw PCM audio bytes
            language: Language code (en, es, fr, etc.)
            initial_prompt: Context for better accuracy
            
        Yields:
            dict: {"start": float, "end": float, "text": str, "confidence": float}
        """
        if not self.is_initialized:
            await self.initialize()
        
        try:
            # Convert PCM to float32
            audio_float = self.pcm_to_float32(audio_data)
            
            # Transcribe in executor to avoid blocking
            loop = asyncio.get_event_loop()
            segments, info = await loop.run_in_executor(
                None,
                lambda: self.model.transcribe(
                    audio_float,
                    language=language,
                    initial_prompt=initial_prompt,
                    vad_filter=True,  # Voice Activity Detection
                    vad_parameters=dict(
                        threshold=0.5,
                        min_speech_duration_ms=250,
                        min_silence_duration_ms=500
                    ),
                    beam_size=5,
                    best_of=5,
                    temperature=0.0
                )
            )
            
            # Convert generator to list to iterate in async context
            segment_list = list(segments)
            
            for segment in segment_list:
                yield {
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text.strip(),
                    "confidence": segment.avg_logprob  # Log probability as confidence
                }
                
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            raise
    
    async def transcribe_stream(
        self,
        audio_buffer: bytearray,
        language: str = "en"
    ) -> AsyncGenerator[dict, None]:
        """
        Transcribe from a growing audio buffer.
        Processes chunks as they accumulate.
        
        Args:
            audio_buffer: Accumulating audio data
            language: Language code
            
        Yields:
            Transcription segments
        """
        processed_length = 0
        
        while True:
            current_length = len(audio_buffer)
            
            # Wait for enough data
            if current_length - processed_length < self.chunk_samples * 2:  # 2 bytes per sample
                await asyncio.sleep(0.1)
                continue
            
            # Extract chunk
            chunk_end = processed_length + (self.chunk_samples * 2)
            chunk_data = bytes(audio_buffer[processed_length:chunk_end])
            
            # Transcribe chunk
            async for segment in self.transcribe_chunk(chunk_data, language):
                # Adjust timestamps relative to call start
                segment["start"] += processed_length / (self.sample_rate * 2)
                segment["end"] += processed_length / (self.sample_rate * 2)
                yield segment
            
            processed_length = chunk_end
    
    def cleanup(self):
        """Clean up resources."""
        if self.model:
            del self.model
            self.model = None
            self.is_initialized = False
            logger.info("Whisper model cleaned up")
