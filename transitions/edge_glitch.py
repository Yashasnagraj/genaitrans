"""
Edge Glitch Transition Effect
Edge detection with glitch artifacts and channel shifts
Creates a stylized, digital distortion transition
"""

import numpy as np
import cv2
from .utils import (
    clamp01, alpha_blend, translate,
    ease_in_out_cubic
)


def edge_glitch(frame_a, frame_b, progress,
               edge_method='sobel',
               shift_amount=10,
               glitch_intensity=1.0,
               color_shift=True,
               noise_amount=0.1):
    """
    Create an edge glitch transition between two frames
    
    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        edge_method: Edge detection method ('sobel', 'canny', 'laplacian')
        shift_amount: Pixel shift for RGB channels
        glitch_intensity: Overall glitch effect intensity
        color_shift: Enable RGB channel shifting
        noise_amount: Amount of digital noise to add
    
    Returns:
        Blended frame with edge glitch effect
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]
    
    # Determine which frame to process
    if p < 0.5:
        source_frame = frame_a
        effect_strength = p * 2  # 0 to 1 for first half
    else:
        source_frame = frame_b
        effect_strength = (1 - p) * 2  # 1 to 0 for second half
    
    # Apply edge detection
    if edge_method == 'sobel':
        edges = detect_edges_sobel(source_frame, effect_strength)
    elif edge_method == 'canny':
        edges = detect_edges_canny(source_frame, effect_strength)
    elif edge_method == 'laplacian':
        edges = detect_edges_laplacian(source_frame, effect_strength)
    else:
        edges = detect_edges_sobel(source_frame, effect_strength)
    
    # Apply glitch effects
    glitched = apply_glitch_effects(
        source_frame, edges, 
        shift_amount * effect_strength * glitch_intensity,
        color_shift, noise_amount * effect_strength
    )
    
    # Blend with transition
    blend_progress = ease_in_out_cubic(p)
    result = alpha_blend(frame_a, frame_b, blend_progress)
    
    # Overlay glitch effect
    if effect_strength > 0:
        result = alpha_blend(result, glitched, effect_strength * glitch_intensity)
    
    return result


def detect_edges_sobel(frame, strength):
    """
    Detect edges using Sobel operator
    """
    # Convert to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Apply Gaussian blur to reduce noise
    blur_size = max(1, int(5 * (1 - strength)))
    if blur_size % 2 == 0:
        blur_size += 1
    gray = cv2.GaussianBlur(gray, (blur_size, blur_size), 0)
    
    # Sobel edge detection
    sobel_x = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    sobel_y = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    
    # Calculate edge magnitude
    edges = cv2.magnitude(sobel_x, sobel_y)
    
    # Normalize and threshold
    edges = cv2.convertScaleAbs(edges)
    threshold = 50 * (1 - strength) + 10
    _, edges = cv2.threshold(edges, threshold, 255, cv2.THRESH_BINARY)
    
    return edges


def detect_edges_canny(frame, strength):
    """
    Detect edges using Canny edge detector
    """
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Adjust thresholds based on strength
    low_threshold = int(50 * (1 - strength) + 10)
    high_threshold = int(150 * (1 - strength) + 30)
    
    edges = cv2.Canny(gray, low_threshold, high_threshold)
    
    return edges


def detect_edges_laplacian(frame, strength):
    """
    Detect edges using Laplacian operator
    """
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    
    # Apply Laplacian
    laplacian = cv2.Laplacian(gray, cv2.CV_32F, ksize=3)
    
    # Convert to absolute values and scale
    edges = cv2.convertScaleAbs(laplacian)
    
    # Threshold
    threshold = 30 * (1 - strength) + 5
    _, edges = cv2.threshold(edges, threshold, 255, cv2.THRESH_BINARY)
    
    return edges


def apply_glitch_effects(frame, edges, shift_amount, 
                         color_shift, noise_amount):
    """
    Apply various glitch effects to the frame
    """
    h, w = frame.shape[:2]
    result = frame.copy()
    
    # RGB channel shifting
    if color_shift and shift_amount > 0:
        b, g, r = cv2.split(result)
        
        # Shift channels in different directions
        shift_int = int(shift_amount)
        if shift_int > 0:
            r = translate(r, shift_int, 0)
            g = translate(g, 0, shift_int // 2)
            b = translate(b, -shift_int, 0)
        
        result = cv2.merge([b, g, r])
    
    # Apply edge overlay with color
    if edges is not None:
        # Convert edges to 3-channel
        edges_colored = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        
        # Add color to edges
        edges_colored[:, :, 0] = edges_colored[:, :, 0] * 0.3  # Less blue
        edges_colored[:, :, 1] = edges_colored[:, :, 1] * 1.0  # Full green
        edges_colored[:, :, 2] = edges_colored[:, :, 2] * 0.7  # Some red
        
        # Blend edges with result
        edge_mask = (edges > 0).astype(np.float32)
        edge_mask = np.stack([edge_mask] * 3, axis=-1)
        result = result * (1 - edge_mask * 0.7) + edges_colored * edge_mask * 0.7
        result = result.astype(np.uint8)
    
    # Add digital noise
    if noise_amount > 0:
        noise = np.random.randn(h, w, 3) * 255 * noise_amount
        result = np.clip(result.astype(np.float32) + noise, 0, 255).astype(np.uint8)
    
    return result


def datamosh_glitch(frame_a, frame_b, progress,
                    block_size=16,
                    displacement_amount=30):
    """
    Datamoshing-style glitch effect
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        block_size: Size of glitch blocks
        displacement_amount: Maximum pixel displacement
    
    Returns:
        Frame with datamosh effect
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]
    
    # Create base blend
    result = alpha_blend(frame_a, frame_b, p)
    
    # Calculate glitch intensity
    glitch_intensity = np.sin(p * np.pi)
    
    if glitch_intensity > 0.1:
        # Create random block displacements
        num_blocks_y = h // block_size + 1
        num_blocks_x = w // block_size + 1
        
        for by in range(num_blocks_y):
            for bx in range(num_blocks_x):
                # Random chance of glitching this block
                if np.random.random() < glitch_intensity * 0.3:
                    # Block coordinates
                    y1 = by * block_size
                    y2 = min(y1 + block_size, h)
                    x1 = bx * block_size
                    x2 = min(x1 + block_size, w)
                    
                    # Random displacement
                    dx = np.random.randint(-displacement_amount, displacement_amount)
                    dy = np.random.randint(-displacement_amount // 2, displacement_amount // 2)
                    
                    # Source coordinates (with bounds checking)
                    src_x1 = np.clip(x1 + dx, 0, w - (x2 - x1))
                    src_y1 = np.clip(y1 + dy, 0, h - (y2 - y1))
                    src_x2 = src_x1 + (x2 - x1)
                    src_y2 = src_y1 + (y2 - y1)
                    
                    # Copy displaced block
                    if np.random.random() < 0.5:
                        # From frame A
                        result[y1:y2, x1:x2] = frame_a[src_y1:src_y2, src_x1:src_x2]
                    else:
                        # From frame B
                        result[y1:y2, x1:x2] = frame_b[src_y1:src_y2, src_x1:src_x2]
    
    return result


def scan_line_glitch(frame_a, frame_b, progress,
                     line_height=2,
                     offset_amount=20):
    """
    Horizontal scan line glitch effect
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        line_height: Height of scan lines
        offset_amount: Maximum horizontal offset
    
    Returns:
        Frame with scan line glitch
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]
    
    # Base blend
    result = alpha_blend(frame_a, frame_b, p)
    
    # Calculate effect intensity
    effect_intensity = np.sin(p * np.pi)
    
    if effect_intensity > 0:
        # Apply scan line distortions
        for y in range(0, h, line_height * 2):
            if np.random.random() < effect_intensity * 0.5:
                # Random offset for this scan line
                offset = int(np.random.uniform(-offset_amount, offset_amount) * effect_intensity)
                
                # Shift the scan line
                y_end = min(y + line_height, h)
                if offset > 0:
                    result[y:y_end, offset:] = result[y:y_end, :-offset]
                elif offset < 0:
                    result[y:y_end, :offset] = result[y:y_end, -offset:]
                
                # Occasionally insert lines from other frame
                if np.random.random() < 0.3:
                    if p < 0.5:
                        result[y:y_end] = frame_b[y:y_end]
                    else:
                        result[y:y_end] = frame_a[y:y_end]
    
    return result


def digital_corruption(frame_a, frame_b, progress,
                       corruption_blocks=10,
                       bit_depth_reduction=False):
    """
    Digital corruption/artifact effect
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        corruption_blocks: Number of corrupted blocks
        bit_depth_reduction: Apply bit depth reduction effect
    
    Returns:
        Frame with digital corruption
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]
    
    # Base blend
    result = alpha_blend(frame_a, frame_b, p)
    
    # Calculate corruption intensity
    corruption_intensity = np.sin(p * np.pi)
    
    if corruption_intensity > 0:
        # Add random corruption blocks
        for _ in range(int(corruption_blocks * corruption_intensity)):
            # Random block size and position
            block_w = np.random.randint(10, 100)
            block_h = np.random.randint(10, 100)
            x = np.random.randint(0, max(1, w - block_w))
            y = np.random.randint(0, max(1, h - block_h))
            
            # Type of corruption
            corruption_type = np.random.choice(['solid', 'invert', 'shift', 'noise'])
            
            if corruption_type == 'solid':
                # Solid color block
                color = np.random.randint(0, 256, 3)
                result[y:y+block_h, x:x+block_w] = color
            
            elif corruption_type == 'invert':
                # Invert colors
                result[y:y+block_h, x:x+block_w] = \
                    255 - result[y:y+block_h, x:x+block_w]
            
            elif corruption_type == 'shift':
                # Bit shift
                result[y:y+block_h, x:x+block_w] = \
                    np.left_shift(result[y:y+block_h, x:x+block_w], 1)
            
            elif corruption_type == 'noise':
                # Random noise
                noise = np.random.randint(0, 256, (block_h, block_w, 3))
                result[y:y+block_h, x:x+block_w] = noise
        
        # Bit depth reduction
        if bit_depth_reduction:
            levels = max(2, int(8 - 6 * corruption_intensity))
            result = (result // (256 // levels)) * (256 // levels)
    
    return result.astype(np.uint8)


def create_edge_glitch_sequence(frames_a, frames_b, duration_frames,
                               glitch_type='standard',
                               **kwargs):
    """
    Create a sequence of frames for an edge glitch transition
    
    Args:
        frames_a: List of frames from first clip
        frames_b: List of frames from second clip
        duration_frames: Number of frames for transition
        glitch_type: 'standard', 'datamosh', 'scanline', 'corruption'
        **kwargs: Additional arguments for glitch function
    
    Returns:
        List of transition frames
    """
    transition_frames = []
    
    # Select glitch function
    glitch_functions = {
        'standard': edge_glitch,
        'datamosh': datamosh_glitch,
        'scanline': scan_line_glitch,
        'corruption': digital_corruption
    }
    
    glitch_func = glitch_functions.get(glitch_type, edge_glitch)
    
    # Use appropriate frames for transition
    frame_a = frames_a[-1] if frames_a else None
    frame_b = frames_b[0] if frames_b else None
    
    if frame_a is None or frame_b is None:
        return []
    
    for i in range(duration_frames):
        progress = i / (duration_frames - 1)
        
        # Apply transition
        result = glitch_func(frame_a, frame_b, progress, **kwargs)
        transition_frames.append(result)
    
    return transition_frames