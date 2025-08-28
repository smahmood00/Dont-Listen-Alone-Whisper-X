# Don't Listen Alone WhisperX

An advanced video generation pipeline that combines WhisperX subtitle generation with automated content creation for educational and entertainment videos.

## Features

- **WhisperX Integration**: Advanced subtitle generation with word-level timing and karaoke effects
- **Anti-Flickering Subtitles**: ASS format implementation with proper karaoke timing to eliminate subtitle flickering
- **CPU Optimization**: 2x faster processing compared to standard implementations
- **Batch Processing**: Memory-efficient scene processing with configurable batch sizes
- **Automated Pipeline**: Complete workflow from story generation to final video output
- **YouTube Integration**: Automated upload and scheduling capabilities

## Project Structure

```
├── test_project/                 # Main project directory
│   ├── src/                     # Source code
│   │   ├── bedtime_history_pipeline.py    # Main pipeline
│   │   ├── optimized_whisperx.py          # Optimized WhisperX module
│   │   ├── bedtime_video_creator.py       # Video creation engine
│   │   ├── subtitle_generator.py          # Subtitle processing
│   │   └── ...                           # Other core modules
│   ├── requirements.txt         # Python dependencies
│   └── README.md               # Project documentation
├── test_*.py                    # Test scripts and validation
└── whisper_x.py                # WhisperX wrapper
```

## Key Components

### WhisperX Subtitle Generation
- **Karaoke Effects**: Word-level highlighting with proper timing
- **ASS Format**: Advanced subtitle styling with background boxes and borders
- **Anti-Flickering**: Single dialogue events with internal timing tags

### Video Creation Pipeline
- **Story Generation**: AI-powered content creation
- **Image Generation**: Automated scene visualization
- **Audio Generation**: TTS integration with timing synchronization
- **Video Assembly**: Final video compilation with effects

### Optimization Features
- **CPU Processing**: Optimized for CPU-only environments
- **Memory Management**: Batch processing to handle large projects
- **Performance**: 2x speed improvement over standard implementations

## Installation

1. Clone the repository:
```bash
git clone https://github.com/[username]/dont-listen-alone-whisperx.git
cd dont-listen-alone-whisperx
```

2. Create and activate virtual environment:
```bash
python -m venv dla_env
source dla_env/bin/activate  # On Windows: dla_env\Scripts\activate
```

3. Install dependencies:
```bash
cd test_project
pip install -r requirements.txt
```

4. Configure API keys (copy and modify the template):
```bash
cp config_template.py src/config.py
# Edit src/config.py with your API keys
```

## Usage

### Basic Video Generation
```python
from src.bedtime_history_pipeline import BedtimeHistoryPipeline

pipeline = BedtimeHistoryPipeline()
pipeline.generate_video(topic="Ancient Rome", duration=300)
```

### WhisperX Subtitle Generation
```python
from src.optimized_whisperx import OptimizedWhisperX

whisperx = OptimizedWhisperX()
subtitles = whisperx.generate_subtitles(audio_file="story.wav")
```

### Test Scripts
- `test_whisperx_simple.py` - Basic WhisperX functionality
- `test_karaoke_ass.py` - Karaoke subtitle testing
- `test_optimized_karaoke.py` - Optimized implementation validation
- `test_5_scenes_video.py` - Complete pipeline testing

## Configuration

The project uses several configuration files:
- `src/config.py` - API keys and service configurations
- `requirements.txt` - Python package dependencies
- `.gitignore` - Git ignore patterns for the project

## Technical Details

### Subtitle Processing
- Uses ASS subtitle format for advanced styling
- Implements `\K` tags for single-word highlighting
- `BackColour=&H80000000` for semi-transparent backgrounds
- `BorderStyle=3` for outline and background box combination

### Performance Optimizations
- CPU-only processing (no GPU requirements)
- Batch processing with configurable batch sizes (default: 20 scenes)
- Memory-efficient handling of large video projects
- Optimized WhisperX module for faster processing

## Dependencies

Key packages include:
- `whisperx` - Speech recognition and alignment
- `phonemizer-fork==3.3.1` - Phonetic processing
- `torch` - Deep learning framework
- `ffmpeg-python` - Video processing
- Additional dependencies listed in `requirements.txt`

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- WhisperX team for the original speech recognition framework
- OpenAI for Whisper model
- Contributors to the phonemizer project