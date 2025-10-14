"""
Base utilities for video transitions
Common functions for easing, blending, and image transformations
"""

import math
import numpy as np
import cv2


# ========== EASING FUNCTIONS ==========
def ease_in_cubic(p):
    """Cubic ease-in: slow start, accelerating"""
    return p * p * p


def ease_out_cubic(p):
    """Cubic ease-out: fast start, decelerating"""
    return 1 - pow(1 - p, 3)


def ease_in_out_cubic(p):
    """Cubic ease-in-out: slow start and end, fast middle"""
    return 4 * p * p * p if p < 0.5 else 1 - pow(-2 * p + 2, 3) / 2


def ease_in_quint(p):
    """Quintic ease-in: very slow start, sharp acceleration"""
    return p ** 5


def ease_out_quint(p):
    """Quintic ease-out: sharp start, very slow end"""
    return 1 - pow(1 - p, 5)


def ease_in_out_quint(p):
    """Quintic ease-in-out: very slow start and end, very fast middle"""
    return 16 * p ** 5 if p < 0.5 else 1 - pow(-2 * p + 2, 5) / 2


# ========== CINEMATIC EASING FUNCTIONS ==========
def ease_anticipation(p, anticipation=0.1, overshoot=0.05):
    """Cinematic easing with anticipation and overshoot (like camera movements)"""
    if p < anticipation:
        # Slight backward movement (anticipation)
        return -0.1 * (p / anticipation)
    elif p < 1.0:
        # Main movement with overshoot
        adjusted_p = (p - anticipation) / (1.0 - anticipation)
        base = ease_in_out_cubic(adjusted_p)
        return base * (1.0 + overshoot) - 0.1
    else:
        # Settle back to final position
        return 1.0


def ease_camera_whip(p, acceleration=2.5):
    """Realistic camera whip pan easing (fast acceleration, gradual deceleration)"""
    if p < 0.3:
        # Rapid acceleration
        return ease_in_cubic(p / 0.3) * 0.7
    else:
        # Gradual deceleration with momentum
        remaining = (p - 0.3) / 0.7
        return 0.7 + 0.3 * ease_out_quint(remaining)


def ease_zoom_breathing(p, breathing_intensity=0.02):
    """Lens breathing effect during zoom (slight focus shift)"""
    base = ease_in_out_cubic(p)
    breathing = breathing_intensity * np.sin(p * np.pi * 4)  # 4 breaths during transition
    return base + breathing


def ease_exposure_adaptation(p, lag_factor=0.15):
    """Simulates camera auto-exposure lag (not instant adjustment)"""
    # Exponential approach to target exposure
    return 1.0 - np.exp(-p / lag_factor)


def clamp01(x):
    """Clamp value between 0 and 1"""
    return max(0.0, min(1.0, float(x)))


# ========== BLENDING FUNCTIONS ==========
def alpha_blend(a, b, alpha):
    """
    Blend two images with alpha transparency
    Args:
        a: First image (numpy array)
        b: Second image (numpy array)
        alpha: Blend factor (0=all a, 1=all b) or HxW mask
    Returns:
        Blended image
    """
    if np.isscalar(alpha):
        return cv2.addWeighted(a, 1 - alpha, b, alpha, 0)
    
    # Handle 2D mask
    if alpha.ndim == 2:
        alpha = alpha[..., None]
    
    alpha = alpha.astype(np.float32)
    result = (a.astype(np.float32) * (1 - alpha) + 
              b.astype(np.float32) * alpha)
    return result.clip(0, 255).astype(np.uint8)


def multi_sample_blend(samples):
    """
    Average multiple images together
    Used for motion blur effects
    """
    if not samples:
        return None
    
    acc = np.zeros_like(samples[0], dtype=np.float32)
    w = 1.0 / len(samples)
    for s in samples:
        acc += s.astype(np.float32) * w
    return acc.clip(0, 255).astype(np.uint8)


def physics_motion_blur(img, velocity_x, velocity_y, frame_rate=24, samples=8):
    """
    Physics-accurate motion blur based on velocity and frame rate
    
    Args:
        img: Input image
        velocity_x, velocity_y: Motion velocity in pixels per second
        frame_rate: Frame rate for blur calculation
        samples: Number of samples for blur quality
    """
    # Calculate blur distance based on frame rate
    blur_distance_x = velocity_x / frame_rate
    blur_distance_y = velocity_y / frame_rate
    
    if abs(blur_distance_x) < 0.5 and abs(blur_distance_y) < 0.5:
        return img  # No significant blur needed
    
    # Generate motion blur samples
    blur_samples = []
    for i in range(samples):
        t = i / (samples - 1)
        offset_x = blur_distance_x * (t - 0.5)
        offset_y = blur_distance_y * (t - 0.5)
        
        # Apply sub-pixel translation
        shifted = translate(img, offset_x, offset_y)
        blur_samples.append(shifted)
    
    return multi_sample_blend(blur_samples)


def add_camera_shake(img, intensity, frame_progress, shake_frequency=8.0):
    """
    Add realistic camera shake during fast movements
    
    Args:
        img: Input image
        intensity: Shake intensity (0.0 to 1.0)
        frame_progress: Current frame position in transition (0.0 to 1.0)
        shake_frequency: Shake frequency in Hz
    """
    if intensity <= 0:
        return img
    
    # Generate shake pattern (random but smooth)
    shake_x = intensity * 3.0 * np.sin(frame_progress * 2 * np.pi * shake_frequency + 0.5)
    shake_y = intensity * 2.0 * np.sin(frame_progress * 2 * np.pi * shake_frequency * 0.7 + 1.2)
    
    # Add micro-jitter for realism
    jitter_x = intensity * 0.5 * (np.random.random() - 0.5)
    jitter_y = intensity * 0.5 * (np.random.random() - 0.5)
    
    total_x = shake_x + jitter_x
    total_y = shake_y + jitter_y
    
    return translate(img, total_x, total_y)


# ========== GEOMETRIC TRANSFORMATIONS ==========
def translate(img, tx, ty):
    """
    Translate image by (tx, ty) pixels
    Uses border replication for out-of-bounds areas
    """
    h, w = img.shape[:2]
    M = np.float32([[1, 0, tx], [0, 1, ty]])
    return cv2.warpAffine(img, M, (w, h), 
                         flags=cv2.INTER_LINEAR, 
                         borderMode=cv2.BORDER_REPLICATE)


def rotate(img, angle_deg, scale=1.0):
    """
    Rotate image around center by angle_deg degrees
    Optional scale factor for simultaneous zoom
    """
    h, w = img.shape[:2]
    center = (w / 2, h / 2)
    M = cv2.getRotationMatrix2D(center, angle_deg, scale)
    return cv2.warpAffine(img, M, (w, h), 
                         flags=cv2.INTER_LINEAR, 
                         borderMode=cv2.BORDER_REPLICATE)


def zoom(img, factor):
    """
    Zoom image by factor, center-cropped to original size
    factor > 1: zoom in, factor < 1: zoom out
    """
    h, w = img.shape[:2]
    nh, nw = int(h * factor), int(w * factor)
    
    # Resize image
    z = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    
    # Center crop/pad back to original size
    if factor > 1:
        # Crop center
        top = max(0, (nh - h) // 2)
        left = max(0, (nw - w) // 2)
        z = z[top:top + h, left:left + w]
    
    # Ensure output matches input size
    if z.shape[0] != h or z.shape[1] != w:
        canvas = np.zeros_like(img)
        ch, cw = z.shape[:2]
        y_off = (h - ch) // 2
        x_off = (w - cw) // 2
        canvas[y_off:y_off + ch, x_off:x_off + cw] = z
        z = canvas
    
    return z


# ========== BLUR KERNELS ==========
def directional_kernel(length, angle_deg):
    """Create directional motion blur kernel"""
    # Implementation continues...
    pass


# ========== CINEMATIC LENS EFFECTS ==========
def add_chromatic_aberration(img, intensity=2.0, center=None):
    """
    Add chromatic aberration (color fringing) like real lenses
    
    Args:
        img: Input image
        intensity: Aberration intensity in pixels
        center: Center point for aberration (default: image center)
    """
    h, w = img.shape[:2]
    if center is None:
        center = (w // 2, h // 2)
    
    # Split into color channels
    b, g, r = cv2.split(img)
    
    # Create radial displacement maps
    y, x = np.ogrid[:h, :w]
    dist = np.sqrt((x - center[0])**2 + (y - center[1])**2)
    max_dist = np.sqrt(center[0]**2 + center[1]**2)
    
    # Normalize distance
    norm_dist = dist / max_dist
    
    # Apply different shifts to each channel (red shifts outward most)
    shift_r = intensity * norm_dist * 0.8
    shift_g = intensity * norm_dist * 0.3  # Green least affected
    shift_b = -intensity * norm_dist * 0.5  # Blue shifts inward
    
    # Apply radial shifts
    def apply_radial_shift(channel, shift):
        angle = np.arctan2(y - center[1], x - center[0])
        new_x = x + shift * np.cos(angle)
        new_y = y + shift * np.sin(angle)
        
        # Clamp coordinates
        new_x = np.clip(new_x, 0, w - 1)
        new_y = np.clip(new_y, 0, h - 1)
        
        # Bilinear interpolation
        return cv2.remap(channel, new_x.astype(np.float32), new_y.astype(np.float32), 
                        cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    
    r_shifted = apply_radial_shift(r, shift_r)
    g_shifted = apply_radial_shift(g, shift_g)
    b_shifted = apply_radial_shift(b, shift_b)
    
    return cv2.merge([b_shifted, g_shifted, r_shifted])


def add_vignetting(img, intensity=0.3, falloff=1.5):
    """
    Add lens vignetting (darker edges)
    
    Args:
        img: Input image
        intensity: Vignetting strength (0.0 to 1.0)
        falloff: Falloff curve (higher = sharper edge)
    """
    h, w = img.shape[:2]
    center_x, center_y = w // 2, h // 2
    
    # Create radial distance map
    y, x = np.ogrid[:h, :w]
    dist = np.sqrt((x - center_x)**2 + (y - center_y)**2)
    max_dist = np.sqrt(center_x**2 + center_y**2)
    
    # Normalize and apply vignette curve
    norm_dist = dist / max_dist
    vignette = 1.0 - intensity * np.power(norm_dist, falloff)
    vignette = np.clip(vignette, 0.0, 1.0)
    
    # Apply to all channels
    if len(img.shape) == 3:
        vignette = vignette[..., np.newaxis]
    
    return (img.astype(np.float32) * vignette).astype(np.uint8)


def simulate_exposure_change(img, exposure_stops, adaptation_curve=None):
    """
    Simulate camera exposure changes with realistic adaptation
    
    Args:
        img: Input image
        exposure_stops: Exposure change in stops (+/- values)
        adaptation_curve: Custom adaptation curve function
    """
    # Convert exposure stops to linear multiplier
    exposure_multiplier = 2 ** exposure_stops
    
    # Apply exposure change
    exposed = img.astype(np.float32) * exposure_multiplier
    
    # Simulate sensor response curve (slight S-curve)
    if adaptation_curve is None:
        # Default film-like response
        normalized = exposed / 255.0
        adapted = np.power(normalized, 0.9)  # Slight compression in highlights
        result = adapted * 255.0
    else:
        result = adaptation_curve(exposed)
    
    # Add slight color temperature shift for extreme exposures
    if abs(exposure_stops) > 1.0:
        # Warm shift for underexposure, cool for overexposure
        temp_shift = -exposure_stops * 0.1
        result = adjust_color_temperature(result, temp_shift)
    
    return np.clip(result, 0, 255).astype(np.uint8)


def adjust_color_temperature(img, shift):
    """
    Adjust color temperature (shift > 0 = warmer, shift < 0 = cooler)
    """
    if abs(shift) < 0.01:
        return img
    
    # Simple color temperature adjustment
    b, g, r = cv2.split(img.astype(np.float32))
    
    if shift > 0:  # Warmer
        r = r * (1.0 + shift * 0.3)
        b = b * (1.0 - shift * 0.2)
    else:  # Cooler
        b = b * (1.0 - shift * 0.3)
        r = r * (1.0 + shift * 0.2)
    
    return cv2.merge([b, g, r])


def add_film_grain(img, intensity=0.1, grain_size=1.0):
    """
    Add film grain for organic, cinematic feel
    
    Args:
        img: Input image
        intensity: Grain intensity (0.0 to 1.0)
        grain_size: Grain particle size multiplier
    """
    h, w = img.shape[:2]
    
    # Generate noise at different scales for realistic grain
    noise_scale1 = max(1, int(grain_size))
    noise_scale2 = max(1, int(grain_size * 0.5))
    
    # Create multi-scale noise
    noise1 = np.random.normal(0, 1, (h // noise_scale1, w // noise_scale1))
    noise2 = np.random.normal(0, 1, (h // noise_scale2, w // noise_scale2))
    
    # Resize noise to image size
    noise1 = cv2.resize(noise1, (w, h))
    noise2 = cv2.resize(noise2, (w, h))
    
    # Combine noise scales
    combined_noise = noise1 * 0.7 + noise2 * 0.3
    
    # Apply to image with luminance-dependent intensity
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    luma_factor = 1.0 - (gray.astype(np.float32) / 255.0) * 0.5  # Less grain in highlights
    
    # Apply grain - ensure proper broadcasting
    if len(img.shape) == 3:
        # For color images, expand luma_factor to match dimensions
        grain = combined_noise[..., np.newaxis] * intensity * 15 * luma_factor[..., np.newaxis]
    else:
        # For grayscale images
        grain = combined_noise * intensity * 15 * luma_factor
    
    result = img.astype(np.float32) + grain
    
    return np.clip(result, 0, 255).astype(np.uint8)
    """
    Create a line-shaped normalized kernel for motion blur at angle
    """
    if length < 1:
        return np.array([[1.0]], np.float32)
    
    rad = math.radians(angle_deg)
    dx, dy = math.cos(rad), math.sin(rad)
    L = max(1, int(length))
    
    # Create kernel
    k = np.zeros((L, L), np.float32)
    cx = cy = (L - 1) / 2
    
    # Draw a line across the kernel
    for i in range(L):
        x = int(round(cx + (i - cx) * dx))
        y = int(round(cy + (i - cy) * dy))
        if 0 <= y < L and 0 <= x < L:
            k[y, x] = 1.0
    
    # Smooth the kernel
    k = cv2.GaussianBlur(k, (0, 0), sigmaX=L / 12, sigmaY=L / 12)
    
    # Normalize
    k_sum = k.sum()
    if k_sum != 0:
        k /= k_sum
    
    return k


def radial_blur_kernel(size, intensity):
    """
    Create a radial blur kernel
    """
    k = np.zeros((size, size), np.float32)
    center = (size - 1) / 2
    
    for y in range(size):
        for x in range(size):
            dist = np.sqrt((x - center) ** 2 + (y - center) ** 2)
            k[y, x] = np.exp(-dist / (intensity + 1e-6))
    
    # Normalize
    k /= k.sum()
    return k


# ========== UTILITY FUNCTIONS ==========
def ensure_same_size(img1, img2):
    """
    Ensure two images have the same dimensions
    Resizes img2 to match img1 if different
    """
    h1, w1 = img1.shape[:2]
    h2, w2 = img2.shape[:2]
    
    if h1 != h2 or w1 != w2:
        return cv2.resize(img2, (w1, h1), interpolation=cv2.INTER_LINEAR)
    return img2


def create_gradient_mask(width, height, direction='horizontal', inverse=False):
    """
    Create a gradient mask for transitions
    """
    if direction == 'horizontal':
        mask = np.linspace(0, 1, width, dtype=np.float32)
        mask = np.tile(mask, (height, 1))
    elif direction == 'vertical':
        mask = np.linspace(0, 1, height, dtype=np.float32)
        mask = np.tile(mask.reshape(-1, 1), (1, width))
    elif direction == 'radial':
        center_x, center_y = width / 2, height / 2
        y, x = np.ogrid[:height, :width]
        dist = np.sqrt((x - center_x) ** 2 + (y - center_y) ** 2)
        max_dist = np.sqrt(center_x ** 2 + center_y ** 2)
        mask = dist / max_dist
    else:
        mask = np.ones((height, width), dtype=np.float32)
    
    if inverse:
        mask = 1.0 - mask
    
    return mask


def apply_vignette(img, strength=0.5):
    """
    Apply vignette effect to darken edges
    """
    h, w = img.shape[:2]
    mask = create_gradient_mask(w, h, 'radial', inverse=True)
    mask = np.power(mask, strength)
    mask = np.stack([mask] * 3, axis=-1)
    
    return (img.astype(np.float32) * mask).clip(0, 255).astype(np.uint8)


# ========== TIER 2: PERCEPTUAL ENHANCEMENT ==========
def add_sensor_bloom(img, intensity=0.5, bloom_radius=15):
    """
    Add sensor blooming effect for very bright exposures
    
    Args:
        img: Input image
        intensity: Bloom intensity (0.0 to 1.0)
        bloom_radius: Radius of bloom effect in pixels
    """
    if intensity <= 0:
        return img
    
    # Create bloom mask from bright areas
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    bright_mask = (gray > 200).astype(np.float32)
    
    # Blur the bright areas to create bloom
    kernel_size = max(3, int(bloom_radius) * 2 + 1)
    bloomed = cv2.GaussianBlur(img.astype(np.float32), (kernel_size, kernel_size), bloom_radius / 3)
    
    # Apply bloom only to bright areas
    bloom_mask_3d = bright_mask[..., np.newaxis]
    bloom_effect = bloomed * bloom_mask_3d * intensity
    
    result = img.astype(np.float32) + bloom_effect
    return np.clip(result, 0, 255).astype(np.uint8)


def add_persistence_of_vision(current_frame, previous_frame, persistence_factor=0.15):
    """
    Simulate persistence of vision (retinal lag)
    
    Args:
        current_frame: Current frame
        previous_frame: Previous frame
        persistence_factor: How much previous frame persists (0.0 to 1.0)
    """
    if previous_frame is None or persistence_factor <= 0:
        return current_frame
    
    # Blend current frame with fading previous frame
    faded_previous = (previous_frame.astype(np.float32) * persistence_factor).astype(np.uint8)
    return alpha_blend(current_frame, faded_previous, persistence_factor * 0.3)


def add_saccadic_masking(img, motion_intensity, mask_strength=0.2):
    """
    Simulate saccadic masking (vision suppression during rapid eye movement)
    
    Args:
        img: Input image
        motion_intensity: How fast motion is happening (0.0 to 1.0)
        mask_strength: Strength of masking effect
    """
    if motion_intensity < 0.3:  # No masking for slow motion
        return img
    
    # Calculate masking intensity based on motion
    mask_factor = min(1.0, (motion_intensity - 0.3) / 0.7) * mask_strength
    
    # Apply slight blur and contrast reduction during fast motion
    if mask_factor > 0:
        blurred = cv2.GaussianBlur(img, (5, 5), 1.0)
        masked = alpha_blend(img, blurred, mask_factor)
        
        # Slight contrast reduction
        contrast_factor = 1.0 - mask_factor * 0.3
        result = (masked.astype(np.float32) * contrast_factor).astype(np.uint8)
        return result
    
    return img


def add_attention_vignette(img, attention_center=None, intensity=0.3, falloff=1.5):
    """
    Add attention-guiding vignette effect
    
    Args:
        img: Input image
        attention_center: (x, y) center point, None for image center
        intensity: Vignette intensity
        falloff: Falloff curve sharpness
    """
    h, w = img.shape[:2]
    
    if attention_center is None:
        center_x, center_y = w // 2, h // 2
    else:
        center_x, center_y = attention_center
    
    # Create attention-guided radial mask
    y, x = np.ogrid[:h, :w]
    dist = np.sqrt((x - center_x)**2 + (y - center_y)**2)
    max_dist = np.sqrt(center_x**2 + center_y**2)
    
    # Create smooth attention falloff
    norm_dist = dist / max_dist
    attention_mask = 1.0 - intensity * np.power(norm_dist, falloff)
    attention_mask = np.clip(attention_mask, 1.0 - intensity, 1.0)
    
    # Apply to all channels
    if len(img.shape) == 3:
        attention_mask = attention_mask[..., np.newaxis]
    
    return (img.astype(np.float32) * attention_mask).astype(np.uint8)


def temporal_smoothing(frames_buffer, smoothing_factor=0.1):
    """
    Apply temporal smoothing to prevent flickering
    
    Args:
        frames_buffer: List of recent frames
        smoothing_factor: How much to smooth (0.0 to 1.0)
    """
    if len(frames_buffer) < 2:
        return frames_buffer[-1] if frames_buffer else None
    
    # Weighted average of recent frames
    result = frames_buffer[-1].astype(np.float32)
    total_weight = 1.0
    
    for i in range(len(frames_buffer) - 2, -1, -1):
        weight = smoothing_factor * (0.5 ** (len(frames_buffer) - 1 - i))
        result += frames_buffer[i].astype(np.float32) * weight
        total_weight += weight
    
    return (result / total_weight).astype(np.uint8)


def anti_alias_edges(img, edge_threshold=50, smooth_radius=1):
    """
    Anti-alias moving edges to prevent aliasing artifacts
    
    Args:
        img: Input image
        edge_threshold: Edge detection threshold
        smooth_radius: Smoothing radius for edges
    """
    # Detect edges
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, edge_threshold, edge_threshold * 2)
    
    # Dilate edge mask slightly
    kernel = np.ones((3, 3), np.uint8)
    edge_mask = cv2.dilate(edges, kernel, iterations=1)
    
    # Apply smoothing only to edge areas
    smoothed = cv2.GaussianBlur(img, (smooth_radius * 2 + 1, smooth_radius * 2 + 1), smooth_radius)
    
    # Blend smoothed edges back
    edge_mask_3d = (edge_mask / 255.0)[..., np.newaxis]
    result = img.astype(np.float32) * (1 - edge_mask_3d) + smoothed.astype(np.float32) * edge_mask_3d
    
    return result.astype(np.uint8)