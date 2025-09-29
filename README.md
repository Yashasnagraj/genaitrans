# Video Transitions Library - Python Implementation

A professional video transitions library with 7 main transition effects and 40+ variations, ported from Java to Python for better performance and flexibility.

## 🎬 Transition Effects

### 1. **Whip Pan** (`whip_pan.py`)
- Fast horizontal/vertical panning with motion blur
- Directions: Left-to-Right, Right-to-Left, Top-to-Bottom, Bottom-to-Top
- Advanced version with rotation and zoom

### 2. **Flash** (`flash.py`)
- White flash fade in/out
- Variations: Standard, Exposure boost, Strobe, Colored flash
- Customizable peak position and intensity

### 3. **Swipe/Push** (`swipe.py`)
- Classic push/slide transitions
- Types: Standard (4 directions), Diagonal, Curtain, Iris wipe
- Configurable easing and edge blur

### 4. **Zoom** (`zoom.py`)
- Accelerating zoom with radial blur
- Modes: Zoom In, Zoom Out, Rotate zoom, Dolly zoom, Crash zoom, Lens zoom
- Velocity-based blur intensity

### 5. **Edge Glitch** (`edge_glitch.py`)
- Digital distortion effects
- Types: Edge detection, Datamosh, Scan lines, Digital corruption
- RGB channel shifting and noise

### 6. **Spin** (`spin.py`)
- 360-degree rotation with motion blur
- Variations: Standard, Barrel roll, Multi-axis, Spiral, Turbulent
- Configurable spin degrees and blur strength

### 7. **Blur** (`blur.py`)
- Various blur transitions
- Types: Directional, Radial, Box, Gaussian, Tilt-shift, Lens, Spiral
- Customizable blur parameters

## 📦 Installation

```bash
# Install required packages
pip install -r requirements.txt
```

## 🚀 Quick Start

### Apply All Transitions to Your Videos

```bash
python demo_all_transitions.py
```

This will:
1. Take your two input videos (edge1.mp4, edge2.mp4)
2. Apply all 40+ transition variations
3. Save each transition as a separate video in `transition_outputs/` folder
4. Generate a summary report

### Basic Usage

```python
from video_editor import apply_single_transition

# Apply a single transition between two videos
apply_single_transition(
    "video1.mp4",
    "video2.mp4", 
    "output.mp4",
    transition="ZoomIn",
    duration=0.75
)
```

### Advanced Usage

```python
from video_editor import stitch_videos

# Stitch multiple videos with different transitions
videos = ["clip1.mp4", "clip2.mp4", "clip3.mp4"]
transitions = ["WhipPanLR", "Flash"]

stitch_videos(
    videos,
    transitions,
    "final_output.mp4",
    trans_duration=0.75
)
```

### Using Individual Transitions

```python
import cv2
import numpy as np
from transitions import whip_pan, flash, zoom_transition

# Read frames
frame1 = cv2.imread("frame1.jpg")
frame2 = cv2.imread("frame2.jpg")

# Apply transition at 50% progress
progress = 0.5
result = whip_pan(frame1, frame2, progress, direction='left_to_right')

# Save result
cv2.imwrite("transition_frame.jpg", result)
```

## 📁 Project Structure

```
SAM_PYTRANS/
├── transitions/
│   ├── __init__.py        # Package initialization
│   ├── utils.py           # Common utilities
│   ├── whip_pan.py        # Whip pan transitions
│   ├── flash.py           # Flash transitions
│   ├── swipe.py           # Swipe/push transitions
│   ├── zoom.py            # Zoom transitions
│   ├── edge_glitch.py     # Glitch effects
│   ├── spin.py            # Spin transitions
│   └── blur.py            # Blur transitions
├── video_editor.py         # Main video editing interface
├── demo_all_transitions.py # Demo script
├── requirements.txt        # Dependencies
└── README.md              # This file
```

## 🎯 Performance Comparison

| Aspect | Java Implementation | Python Implementation |
|--------|-------------------|---------------------|
| **Speed** | Slow (CPU-bound) | Fast (NumPy vectorized) |
| **GPU Support** | No | Yes (OpenCV CUDA) |
| **Memory Usage** | High | Optimized |
| **Real-time Preview** | Difficult | Possible |
| **Code Complexity** | Complex | Simple & Readable |

## 🔧 Customization

Each transition supports various parameters:

```python
# Example: Customized whip pan
result = whip_pan(
    frame_a, frame_b, 
    progress=0.5,
    direction='left_to_right',
    strength=2.0,        # Pan distance multiplier
    blur_samples=15,     # Motion blur quality
    blur_intensity=200   # Maximum blur pixels
)

# Example: Customized zoom
result = zoom_transition(
    frame_a, frame_b,
    progress=0.5,
    mode='in',           # or 'out'
    max_scale=4.0,       # Maximum zoom factor
    blur_samples=12,     # Radial blur samples
    easing_power=3.0     # Acceleration curve
)
```

## 📊 Available Transitions List

```python
TRANSITIONS = [
    # Whip Pan (4 variations)
    "WhipPanLR", "WhipPanRL", "WhipPanTB", "WhipPanBT",
    
    # Flash (4 variations)
    "Flash", "FlashExposure", "StrobeFlash", "ColoredFlash",
    
    # Swipe (7 variations)
    "SwipeLR", "SwipeRL", "SwipeTB", "SwipeBT",
    "DiagonalSwipe", "CurtainSwipe", "IrisSwipe",
    
    # Zoom (6 variations)
    "ZoomIn", "ZoomOut", "ZoomRotate", 
    "DollyZoom", "CrashZoom", "LensZoom",
    
    # Edge Glitch (4 variations)
    "EdgeGlitch", "Datamosh", "ScanLines", "DigitalCorruption",
    
    # Spin (5 variations)
    "Spin", "BarrelRoll", "MultiAxisSpin", 
    "SpiralSpin", "TurbulentSpin",
    
    # Blur (7 variations)
    "DirectionalBlur", "RadialBlur", "BoxBlur",
    "GaussianBlur", "TiltShiftBlur", "LensBlur", "SpiralBlur"
]
```

## 🎨 Tips for Best Results

1. **Match Resolution**: Ensure input videos have the same resolution
2. **Frame Rate**: Videos should have similar frame rates
3. **Duration**: Transitions work best between 0.5-1.5 seconds
4. **GPU Acceleration**: Install CUDA-enabled OpenCV for faster processing
5. **Preview First**: Use `preview_transition()` to test before full render

## 🐛 Troubleshooting

### Common Issues:

1. **ImportError**: Make sure all dependencies are installed:
   ```bash
   pip install -r requirements.txt
   ```

2. **Memory Error**: For large videos, process in chunks or reduce resolution

3. **Codec Issues**: Ensure ffmpeg is installed:
   ```bash
   # Windows
   choco install ffmpeg
   
   # Mac
   brew install ffmpeg
   
   # Linux
   sudo apt install ffmpeg
   ```

## 📄 License

This implementation is based on the original Java code and enhanced with Python-specific optimizations.

## 🤝 Contributing

Feel free to add new transitions or improve existing ones! The modular structure makes it easy to add new effects.

---

**Note**: This Python implementation offers significant performance improvements over the Java version, with cleaner code and more flexibility for experimentation.