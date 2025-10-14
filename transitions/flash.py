"""
Flash Transition Effect
White flash fade in/out between clips
Simulates camera flash or bright light transition
"""

import numpy as np
import cv2
from .utils import (
    ease_in_out_cubic, ease_exposure_adaptation, clamp01, alpha_blend,
    apply_vignette, simulate_exposure_change, add_film_grain,
    adjust_color_temperature, add_sensor_bloom, add_persistence_of_vision,
    add_attention_vignette, temporal_smoothing
)


def exposure_curve(t):
    """Realistic camera exposure during flash - asymmetric curve"""
    peak_time = 0.45  # Peak brightness at 45%
    
    if t < peak_time:
        # Ramp up: exponential (sensor overload)
        progress = t / peak_time
        return np.power(progress, 0.6)  # Fast rise
    else:
        # Ramp down: logarithmic (sensor recovery)
        progress = (t - peak_time) / (1.0 - peak_time)
        return 1.0 - np.power(progress, 1.8)  # Slower fall


def brightness_multiplier(exposure):
    """Convert exposure to brightness multiplier - asymptotic approach to white"""
    max_brightness = 8.0  # Peak multiplier
    # Exponential curve approaching max (never pure white)
    return 1.0 + (max_brightness - 1.0) * (1.0 - np.exp(-exposure * 2.5))


def apply_bloom(frame, intensity):
    """Light bloom - bright areas bleed into surroundings"""
    if intensity < 0.1:
        return frame
        
    # Threshold for bloom (only bright areas)
    gray = cv2.cvtColor(frame.astype(np.uint8), cv2.COLOR_BGR2GRAY)
    _, bright_mask = cv2.threshold(gray, 180, 255, cv2.THRESH_BINARY)
    
    # Extract bright areas
    bright_areas = cv2.bitwise_and(frame.astype(np.uint8), frame.astype(np.uint8), mask=bright_mask)
    
    # Blur heavily
    bloom_size = int(intensity * 51)
    if bloom_size % 2 == 0:
        bloom_size += 1  # Must be odd
    bloom_size = max(3, bloom_size)
    
    bloomed = cv2.GaussianBlur(bright_areas, (bloom_size, bloom_size), 0)
    
    # Additive blend
    result = cv2.add(frame.astype(np.uint8), 
                    (bloomed.astype(np.float32) * intensity * 0.4).astype(np.uint8))
    
    return result


def color_temperature_shift(frame, flash_intensity):
    """Warm color shift during flash (simulates flash bulb)"""
    if flash_intensity < 0.1:
        return frame
        
    # Convert to float for processing
    frame_float = frame.astype(np.float32)
    
    # Warm shift: increase red, slightly increase green
    temp_shift = flash_intensity * 20
    
    frame_float[:, :, 2] += temp_shift  # Red channel
    frame_float[:, :, 1] += temp_shift * 0.5  # Green channel
    frame_float[:, :, 0] -= temp_shift * 0.2  # Blue channel
    
    return np.clip(frame_float, 0, 255).astype(np.uint8)


def add_lens_flare(frame, intensity, center):
    """Add lens flare artifacts during bright flash"""
    if intensity < 0.3:
        return frame
        
    h, w = frame.shape[:2]
    flare_layer = np.zeros((h, w, 3), dtype=np.float32)
    
    # Main bright spot at center
    spot_size = int(intensity * 80)
    cv2.circle(flare_layer, center, spot_size, (255, 255, 230), -1)
    
    # Secondary spots (internal reflections)
    num_spots = 4
    for i in range(num_spots):
        angle = (i / num_spots) * 2 * np.pi
        distance = intensity * 200 * (i + 1) / num_spots
        
        spot_x = int(center[0] + np.cos(angle) * distance)
        spot_y = int(center[1] + np.sin(angle) * distance)
        
        if 0 <= spot_x < w and 0 <= spot_y < h:
            spot_radius = int(intensity * 20 * (num_spots - i) / num_spots)
            color = (255 - i*30, 255 - i*40, 200 - i*20)
            cv2.circle(flare_layer, (spot_x, spot_y), spot_radius, color, -1)
    
    # Blur flare layer
    flare_layer = cv2.GaussianBlur(flare_layer, (99, 99), 0)
    
    # Additive blend
    result = frame.astype(np.float32) + flare_layer * 0.6
    return np.clip(result, 0, 255).astype(np.uint8)


def flash_motion_blur(frame, t):
    """Brief camera shake during flash"""
    peak_time = 0.45
    
    # Only blur near peak
    if abs(t - peak_time) > 0.08:
        return frame
    
    # Shake intensity
    shake = (1.0 - abs(t - peak_time) / 0.08) * 3
    
    # Apply small directional blur
    kernel_size = max(3, int(shake * 2))
    if kernel_size % 2 == 0:
        kernel_size += 1
    
    # Simple motion blur
    blurred = cv2.GaussianBlur(frame, (kernel_size, kernel_size), 0)
    
    # Blend with original
    alpha = shake / 3.0  # 0 to 1
    return cv2.addWeighted(frame, 1-alpha, blurred, alpha, 0)


def adaptive_exposure(frame, t, flash_intensity):
    """Simulate camera sensor recovering after flash"""
    if t <= 0.5:
        return frame  # Before recovery
    
    # Recovery progress (0 to 1)
    recovery = (t - 0.5) / 0.5
    
    # Exponential recovery (fast at first, then slower)
    recovery_factor = 1.0 - np.exp(-recovery * 4)
    
    # Initial underexposure after flash
    underexposure = 0.7  # Start at 70% brightness
    
    # Gradually return to normal
    brightness_factor = underexposure + (1.0 - underexposure) * recovery_factor
    
    # Apply adjustment
    adjusted = frame.astype(np.float32) * brightness_factor
    return np.clip(adjusted, 0, 255).astype(np.uint8)


def blend_frames_with_flash(frame1, frame2, t):
    """Crossfade frames during flash peak - transition hidden by brightness"""
    # Transition curve (delayed compared to flash)
    if t < 0.35:
        alpha = 0.0  # Show frame1
    elif t < 0.55:
        # Rapid transition during brightest flash
        alpha = (t - 0.35) / 0.2  # 0 to 1 in 20% window
    else:
        alpha = 1.0  # Show frame2
    
    # Smooth alpha curve
    alpha = ease_in_out_cubic(alpha)
    
    # Blend
    return cv2.addWeighted(frame1, 1-alpha, frame2, alpha, 0)


def enhanced_flash(frame_a, frame_b, progress,
                   intensity='medium',
                   style='camera_flash',
                   color_temp='warm',
                   bloom_intensity=0.7,
                   lens_flare=True,
                   adaptation_lag=True,
                   protect_faces=False):
    """
    Enhanced Flash transition with realistic exposure and light effects
    
    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        intensity: Flash intensity ('subtle', 'medium', 'strong', 'extreme')
        style: Flash style ('camera_flash', 'lightning', 'explosion', 'magic')
        color_temp: Color temperature ('warm', 'cool', 'neutral')
        bloom_intensity: Amount of bloom/glow (0.0-1.0)
        lens_flare: Add lens flare artifacts
        adaptation_lag: Simulate sensor recovery
        protect_faces: Reduce harsh flash on detected faces
    
    Returns:
        Blended frame with enhanced flash effect
    """
    t = clamp01(progress)
    
    # Intensity multipliers
    intensity_map = {
        'subtle': 0.5,
        'medium': 1.0,
        'strong': 1.5,
        'extreme': 2.5
    }
    base_intensity = intensity_map.get(intensity, 1.0)
    
    # Compute flash exposure at time t
    exposure = exposure_curve(t)
    brightness_mult = brightness_multiplier(exposure) * base_intensity
    
    # Blend frames (transition hidden by flash)
    blended = blend_frames_with_flash(frame_a, frame_b, t)
    
    # Apply exposure adjustment (sensor overload)
    exposed = (blended.astype(np.float32) * brightness_mult)
    exposed = np.clip(exposed, 0, 255).astype(np.uint8)
    
    # Apply color temperature shift
    if exposure > 0.2:
        if color_temp == 'warm':
            exposed = color_temperature_shift(exposed, exposure)
        elif color_temp == 'cool':
            # Cool shift (blue-white)
            exposed = color_temperature_shift(exposed, exposure * -0.5)  # Negative for cool
        # 'neutral' uses no shift
    
    # Add bloom effect
    if exposure > 0.4 and bloom_intensity > 0:
        exposed = apply_bloom(exposed, exposure * bloom_intensity)
    
    # Add lens flare
    if lens_flare and exposure > 0.5:
        center = (blended.shape[1]//2, blended.shape[0]//2)
        exposed = add_lens_flare(exposed, exposure, center)
    
    # Add motion blur during flash
    if 0.35 < t < 0.55:
        exposed = flash_motion_blur(exposed, t)
    
    # Apply exposure adaptation (recovery after flash)
    if adaptation_lag and t > 0.5:
        exposed = adaptive_exposure(exposed, t, exposure)
    
    # Add subtle noise (sensor noise during overexposure)
    if exposure > 0.6:
        noise_amount = exposure * 5
        noise = np.random.normal(0, noise_amount, exposed.shape)
        exposed = exposed.astype(np.float32) + noise
        exposed = np.clip(exposed, 0, 255).astype(np.uint8)
    
    return exposed


def flash(frame_a, frame_b, progress,
          peak_position=0.5,
          flash_color=(255, 255, 255),
          intensity=1.0,
          fade_curve='cinematic',
          exposure_adaptation=True,
          color_temperature_shift=True):
    """
    Create a cinematic flash transition between two frames
    
    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        peak_position: Where the flash peaks (0.5 = middle)
        flash_color: Color of the flash (BGR tuple)
        intensity: Maximum flash intensity (0.0 to 1.0)
        fade_curve: Type of fade ('triangular', 'smooth', 'sharp', 'cinematic')
        exposure_adaptation: Simulate realistic camera exposure adaptation
        color_temperature_shift: Add color temperature changes
    
    Returns:
        Blended frame with cinematic flash effect
    """
    p = clamp01(progress)
    
    # Calculate flash intensity based on progress and curve type
    if fade_curve == 'cinematic':
        # Realistic camera flash with exposure lag
        if p <= peak_position:
            # Flash rise with slight anticipation
            normalized_p = p / peak_position
            flash_alpha = ease_exposure_adaptation(normalized_p) * intensity
        else:
            # Flash decay with exponential falloff (realistic sensor recovery)
            decay_p = (p - peak_position) / (1.0 - peak_position)
            flash_alpha = intensity * np.exp(-decay_p * 3.0)  # Exponential decay
    
    elif fade_curve == 'triangular':
        # Simple triangular curve
        if p <= peak_position:
            flash_alpha = (p / peak_position) * intensity
        else:
            flash_alpha = (1.0 - (p - peak_position) / (1.0 - peak_position)) * intensity
    
    elif fade_curve == 'smooth':
        # Smooth sine-based curve
        flash_alpha = np.sin(p * np.pi) * intensity
    
    elif fade_curve == 'sharp':
        # Sharp peak with faster fade
        if p <= peak_position:
            flash_alpha = np.power(p / peak_position, 0.5) * intensity
        else:
            flash_alpha = np.power(1.0 - (p - peak_position) / (1.0 - peak_position), 2) * intensity
    
    else:
        flash_alpha = 0.0
    
    flash_alpha = clamp01(flash_alpha)
    
    # TIER 2: Enhanced transition blending between two videos
    # Calculate proper video transition progress (separate from flash effect)
    
    # Video transition: gradual blend from A to B throughout entire duration
    video_blend_progress = ease_in_out_cubic(p)
    
    # Create base blend between the two input videos
    base_blend = alpha_blend(frame_a, frame_b, video_blend_progress)
    
    # TIER 2: Temporal coherence - smooth frame-to-frame consistency
    # Add slight temporal smoothing to prevent flickering
    temporal_smooth_factor = 0.1
    if hasattr(flash, '_prev_blend'):
        base_blend = alpha_blend(flash._prev_blend, base_blend, 1.0 - temporal_smooth_factor)
    flash._prev_blend = base_blend.copy()
    
    # TIER 2: Human vision modeling - afterimage simulation
    afterimage_intensity = 0.0
    if flash_alpha > 0.7:  # Strong flash creates afterimage
        afterimage_intensity = (flash_alpha - 0.7) * 0.3
        # Afterimage is the inverse of the current frame
        afterimage = 255 - base_blend
        base_blend = alpha_blend(base_blend, afterimage, afterimage_intensity)
    
    # Create flash overlay
    h, w = frame_a.shape[:2]
    flash_overlay = np.full((h, w, 3), flash_color, dtype=np.uint8)
    
    # TIER 2: Attention guidance - selective flash intensity
    # Flash is stronger in center (natural focus point)
    center_x, center_y = w // 2, h // 2
    y, x = np.ogrid[:h, :w]
    dist = np.sqrt((x - center_x)**2 + (y - center_y)**2)
    max_dist = np.sqrt(center_x**2 + center_y**2)
    
    # Create attention-guided falloff
    attention_falloff = 1.0 - (dist / max_dist) * 0.4  # 40% reduction at edges
    attention_falloff = np.clip(attention_falloff, 0.6, 1.0)
    
    # Apply exposure simulation during flash (ENHANCED)
    if flash_alpha > 0.1 and exposure_adaptation:
        # TIER 2: Realistic sensor response with lag
        exposure_stops = flash_alpha * 2.5  # Stronger exposure effect
        
        # Simulate exposure lag - takes time to adapt
        lag_factor = min(1.0, p * 3.0)  # Gradual adaptation
        actual_exposure = exposure_stops * lag_factor
        
        base_blend = simulate_exposure_change(base_blend, actual_exposure)
        
        # TIER 2: Add sensor blooming effect for very bright flash
        if flash_alpha > 0.8:
            bloom_intensity = (flash_alpha - 0.8) * 2.0
            base_blend = add_sensor_bloom(base_blend, bloom_intensity)
    
    # TIER 2: Enhanced color temperature shift with persistence
    if color_temperature_shift and flash_alpha > 0.15:
        # Flash causes cool shift that persists slightly
        base_temp_shift = -flash_alpha * 0.4
        
        # Add persistence - color shift lingers after flash
        persistence_factor = max(0.1, 1.0 - p) if p > 0.5 else 1.0
        final_temp_shift = base_temp_shift * persistence_factor
        
        base_blend = adjust_color_temperature(base_blend, final_temp_shift)
    
    # Apply flash overlay with realistic blending
    if flash_alpha > 0:
        # Create realistic flash falloff (brighter in center)
        center_x, center_y = w // 2, h // 2
        y, x = np.ogrid[:h, :w]
        dist = np.sqrt((x - center_x)**2 + (y - center_y)**2)
        max_dist = np.sqrt(center_x**2 + center_y**2)
        
        # Create radial falloff for flash
        falloff = 1.0 - (dist / max_dist) * 0.3  # 30% reduction at edges
        falloff = np.clip(falloff, 0.7, 1.0)
        
        # Apply falloff to flash alpha
        flash_mask = flash_alpha * falloff[..., np.newaxis]
        result = alpha_blend(base_blend, flash_overlay, flash_mask)
        
        # Add subtle film grain during bright flash
        if flash_alpha > 0.5:
            grain_intensity = (flash_alpha - 0.5) * 0.1
            result = add_film_grain(result, grain_intensity, grain_size=0.8)
    else:
        result = base_blend
    
    return result


def flash_with_exposure(frame_a, frame_b, progress,
                        exposure_boost=2.0,
                        bloom_radius=15):
    """
    Flash transition with exposure adjustment and bloom effect
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        exposure_boost: How much to boost exposure at peak
        bloom_radius: Radius for bloom/glow effect
    
    Returns:
        Frame with advanced flash effect
    """
    import cv2
    
    # Get basic flash
    result = flash(frame_a, frame_b, progress)
    
    # Calculate effect intensity
    effect_intensity = np.sin(progress * np.pi)
    
    if effect_intensity > 0.1:
        # Exposure adjustment
        exposure_factor = 1.0 + (exposure_boost - 1.0) * effect_intensity
        result_float = result.astype(np.float32)
        result_float *= exposure_factor
        
        # Add bloom effect for bright areas
        if bloom_radius > 0:
            # Extract bright areas
            gray = cv2.cvtColor(result, cv2.COLOR_BGR2GRAY)
            _, bright_mask = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)
            
            # Create bloom
            bloom = cv2.GaussianBlur(result, (0, 0), bloom_radius)
            bloom_mask = cv2.GaussianBlur(bright_mask, (0, 0), bloom_radius / 2)
            bloom_mask = bloom_mask.astype(np.float32) / 255.0
            bloom_mask = np.stack([bloom_mask] * 3, axis=-1)
            
            # Apply bloom
            result_float = result_float * (1 - bloom_mask * 0.5) + bloom.astype(np.float32) * bloom_mask * 0.5
        
        result = result_float.clip(0, 255).astype(np.uint8)
    
    return result


def strobe_flash(frame_a, frame_b, progress,
                 strobe_count=3,
                 strobe_duration=0.3):
    """
    Multiple flash strobe effect
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        strobe_count: Number of flashes
        strobe_duration: Duration of strobe section (0-1)
    
    Returns:
        Frame with strobe flash effect
    """
    p = clamp01(progress)
    
    # Determine if we're in strobe section
    strobe_start = 0.5 - strobe_duration / 2
    strobe_end = 0.5 + strobe_duration / 2
    
    if strobe_start <= p <= strobe_end:
        # Calculate strobe position within section
        strobe_progress = (p - strobe_start) / strobe_duration
        strobe_phase = (strobe_progress * strobe_count * 2) % 1.0
        
        # Create on/off pattern
        if strobe_phase < 0.5:
            flash_intensity = 0.8
        else:
            flash_intensity = 0.0
    else:
        flash_intensity = 0.0
    
    # Blend frames
    blend_progress = ease_in_out_cubic(p)
    base_blend = alpha_blend(frame_a, frame_b, blend_progress)
    
    # Apply flash
    if flash_intensity > 0:
        white = np.full_like(base_blend, 255)
        result = alpha_blend(base_blend, white, flash_intensity)
    else:
        result = base_blend
    
    return result


def colored_flash(frame_a, frame_b, progress,
                  start_color=(255, 200, 100),  # Warm white
                  end_color=(100, 200, 255),    # Cool white
                  use_vignette=True):
    """
    Flash transition with color temperature change
    
    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        start_color: Flash color at start (BGR)
        end_color: Flash color at end (BGR)
        use_vignette: Apply vignette to flash
    
    Returns:
        Frame with colored flash effect
    """
    p = clamp01(progress)
    
    # Calculate flash intensity
    flash_intensity = np.sin(p * np.pi)
    
    if flash_intensity > 0:
        # Interpolate flash color
        color_blend = ease_in_out_cubic(p)
        flash_color = tuple(
            int(start_color[i] * (1 - color_blend) + end_color[i] * color_blend)
            for i in range(3)
        )
        
        # Create colored flash overlay
        h, w = frame_a.shape[:2]
        flash_overlay = np.full((h, w, 3), flash_color, dtype=np.uint8)
        
        # Apply vignette to flash if requested
        if use_vignette:
            flash_overlay = apply_vignette(flash_overlay, strength=1.5)
        
        # Blend frames
        blend_progress = ease_in_out_cubic(p)
        base_blend = alpha_blend(frame_a, frame_b, blend_progress)
        
        # Apply flash
        result = alpha_blend(base_blend, flash_overlay, flash_intensity * 0.8)
    else:
        # Just blend frames
        blend_progress = ease_in_out_cubic(p)
        result = alpha_blend(frame_a, frame_b, blend_progress)
    
    return result


def create_flash_sequence(frames_a, frames_b, duration_frames,
                         flash_type='standard',
                         **kwargs):
    """
    Create a sequence of frames for a flash transition
    
    Args:
        frames_a: List of frames from first clip
        frames_b: List of frames from second clip
        duration_frames: Number of frames for transition
        flash_type: Type of flash ('standard', 'exposure', 'strobe', 'colored')
        **kwargs: Additional arguments for flash function
    
    Returns:
        List of transition frames
    """
    transition_frames = []
    
    # Select flash function
    flash_functions = {
        'standard': flash,
        'exposure': flash_with_exposure,
        'strobe': strobe_flash,
        'colored': colored_flash
    }
    
    flash_func = flash_functions.get(flash_type, flash)
    
    # Ensure we have enough frames
    half_duration = duration_frames // 2
    if len(frames_a) < half_duration:
        frames_a = frames_a + [frames_a[-1]] * (half_duration - len(frames_a))
    if len(frames_b) < half_duration:
        frames_b = [frames_b[0]] * (half_duration - len(frames_b)) + frames_b
    
    for i in range(duration_frames):
        progress = i / (duration_frames - 1)
        
        # Select appropriate frames
        if i < half_duration:
            frame_a = frames_a[-(half_duration - i)]
            frame_b = frames_b[0]
        else:
            frame_a = frames_a[-1]
            frame_b = frames_b[i - half_duration]
        
        # Apply transition
        result = flash_func(frame_a, frame_b, progress, **kwargs)
        transition_frames.append(result)
    
    return transition_frames