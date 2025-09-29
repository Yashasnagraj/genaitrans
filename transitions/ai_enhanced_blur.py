"""
AI-Enhanced Blur Transitions
Intelligent blur effects using depth estimation and motion prediction
"""

import numpy as np
import cv2
from .utils import (
    ease_in_out_cubic, clamp01, alpha_blend,
    directional_kernel, multi_sample_blend
)
from .depth_transition import estimate_depth_map
from .ai_models import get_model


def ai_blur_depth_based(frame_a, frame_b, progress,
                        depth_method='gradient',
                        max_blur=30,
                        focus_range=(0.3, 0.7),
                        blur_falloff=2.0):
    """
    Depth-based blur transition with intelligent focus areas

    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        depth_method: Method for depth estimation
        max_blur: Maximum blur kernel size
        focus_range: Depth range to keep in focus (min, max)
        blur_falloff: How quickly blur increases outside focus range

    Returns:
        Frame with depth-based blur
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]

    # Get depth maps
    depth_a = estimate_depth_map(frame_a, depth_method).astype(np.float32) / 255.0
    depth_b = estimate_depth_map(frame_b, depth_method).astype(np.float32) / 255.0

    # Calculate blur intensity based on progress
    blur_intensity = np.sin(p * np.pi)  # Peak blur at middle of transition

    # Create depth-based blur maps
    blur_map_a = _create_depth_blur_map(depth_a, focus_range, max_blur * blur_intensity, blur_falloff)
    blur_map_b = _create_depth_blur_map(depth_b, focus_range, max_blur * blur_intensity, blur_falloff)

    # Apply variable blur based on depth
    blurred_a = _apply_variable_blur(frame_a, blur_map_a)
    blurred_b = _apply_variable_blur(frame_b, blur_map_b)

    # Blend with easing
    eased_p = ease_in_out_cubic(p)
    result = alpha_blend(blurred_a, blurred_b, eased_p)

    # Add bokeh effect for out-of-focus areas
    if blur_intensity > 0.3:
        result = _add_bokeh_effect(result, depth_a if p < 0.5 else depth_b,
                                  focus_range, blur_intensity)

    return result


def _create_depth_blur_map(depth_map, focus_range, max_blur, falloff):
    """
    Create a blur map based on depth

    Args:
        depth_map: Normalized depth map (0-1)
        focus_range: Range of depths in focus
        max_blur: Maximum blur amount
        falloff: Blur falloff rate

    Returns:
        Blur map with kernel sizes for each pixel
    """
    h, w = depth_map.shape
    blur_map = np.zeros_like(depth_map)

    # Calculate distance from focus range
    below_focus = np.maximum(0, focus_range[0] - depth_map)
    above_focus = np.maximum(0, depth_map - focus_range[1])

    # Apply falloff
    distance_from_focus = (below_focus + above_focus) ** (1.0 / falloff)

    # Convert to blur kernel sizes
    blur_map = (distance_from_focus * max_blur).astype(np.uint8)

    # Ensure odd kernel sizes
    blur_map = blur_map + (blur_map % 2 == 0).astype(np.uint8)

    return blur_map


def _apply_variable_blur(frame, blur_map):
    """
    Apply variable blur based on blur map

    Args:
        frame: Input frame
        blur_map: Map of blur kernel sizes

    Returns:
        Blurred frame
    """
    h, w = frame.shape[:2]
    result = frame.copy()

    # Get unique blur values
    unique_blurs = np.unique(blur_map)

    for blur_size in unique_blurs:
        if blur_size <= 1:
            continue

        # Create mask for current blur level
        mask = (blur_map == blur_size).astype(np.uint8)

        # Apply blur to masked region
        blurred = cv2.GaussianBlur(frame, (blur_size, blur_size), blur_size / 3)

        # Blend based on mask
        mask_3channel = np.stack([mask, mask, mask], axis=2)
        result = np.where(mask_3channel, blurred, result)

    return result


def _add_bokeh_effect(frame, depth_map, focus_range, intensity):
    """
    Add bokeh (aesthetic blur) effect to out-of-focus areas

    Args:
        frame: Input frame
        depth_map: Depth map
        focus_range: Focus depth range
        intensity: Effect intensity

    Returns:
        Frame with bokeh effect
    """
    h, w = frame.shape[:2]

    # Identify bright spots in out-of-focus areas
    out_of_focus = ((depth_map < focus_range[0]) |
                    (depth_map > focus_range[1])).astype(np.float32)

    # Convert to grayscale for brightness detection
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    _, bright_spots = cv2.threshold(gray, 200, 255, cv2.THRESH_BINARY)

    # Combine with out-of-focus mask
    bokeh_mask = (bright_spots.astype(np.float32) / 255.0) * out_of_focus * intensity

    if np.max(bokeh_mask) > 0:
        # Create hexagonal bokeh kernel
        kernel_size = int(15 * intensity)
        if kernel_size % 2 == 0:
            kernel_size += 1

        bokeh_kernel = _create_bokeh_kernel(kernel_size)

        # Apply bokeh blur
        bokeh_layer = cv2.filter2D(frame, -1, bokeh_kernel)

        # Blend with original
        bokeh_mask_3ch = np.stack([bokeh_mask, bokeh_mask, bokeh_mask], axis=2)
        result = frame * (1 - bokeh_mask_3ch) + bokeh_layer * bokeh_mask_3ch
        return result.astype(np.uint8)

    return frame


def _create_bokeh_kernel(size):
    """
    Create a hexagonal bokeh blur kernel

    Args:
        size: Kernel size

    Returns:
        Bokeh kernel
    """
    kernel = np.zeros((size, size))
    center = size // 2

    # Create hexagonal shape
    for i in range(size):
        for j in range(size):
            dx = abs(i - center)
            dy = abs(j - center)
            if dx * 0.866 + dy * 0.5 < center:
                kernel[i, j] = 1.0

    # Normalize
    kernel = kernel / np.sum(kernel)
    return kernel


def ai_blur_motion_predicted(frame_a, frame_b, progress,
                             motion_model='optical_flow',
                             max_blur_length=50,
                             samples=10,
                             adaptive_blur=True):
    """
    Motion-predicted blur using AI to estimate motion vectors

    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        motion_model: Model for motion estimation
        max_blur_length: Maximum motion blur length
        samples: Number of samples for motion blur
        adaptive_blur: Adapt blur to local motion

    Returns:
        Frame with AI-predicted motion blur
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]

    try:
        # Estimate motion between frames
        if motion_model == 'optical_flow':
            motion_field = _estimate_optical_flow(frame_a, frame_b)
        else:
            # Use AI model for motion prediction
            model = get_model(motion_model)
            motion_field = model.predict_motion(frame_a, frame_b)

        # Calculate motion magnitude and angle
        magnitude = np.sqrt(motion_field[:, :, 0]**2 + motion_field[:, :, 1]**2)
        angle = np.arctan2(motion_field[:, :, 1], motion_field[:, :, 0])

        # Normalize magnitude
        if np.max(magnitude) > 0:
            magnitude = magnitude / np.max(magnitude)

        # Calculate blur intensity based on progress
        blur_intensity = np.sin(p * np.pi)

        if adaptive_blur:
            # Apply motion blur adaptively based on local motion
            result = _apply_adaptive_motion_blur(
                frame_a, frame_b, p,
                magnitude, angle,
                max_blur_length * blur_intensity,
                samples
            )
        else:
            # Apply uniform directional blur based on dominant motion
            dominant_angle = _get_dominant_motion_angle(angle, magnitude)
            blur_length = np.mean(magnitude) * max_blur_length * blur_intensity

            if blur_length > 1:
                kernel = directional_kernel(blur_length, np.degrees(dominant_angle))
                blurred_a = cv2.filter2D(frame_a, -1, kernel)
                blurred_b = cv2.filter2D(frame_b, -1, kernel)
                result = alpha_blend(blurred_a, blurred_b, ease_in_out_cubic(p))
            else:
                result = alpha_blend(frame_a, frame_b, ease_in_out_cubic(p))

        return result

    except Exception as e:
        print(f"Motion prediction failed: {e}")
        # Fallback to simple directional blur
        return _fallback_directional_blur(frame_a, frame_b, p, max_blur_length)


def _estimate_optical_flow(frame_a, frame_b):
    """
    Estimate optical flow between frames

    Args:
        frame_a: First frame
        frame_b: Second frame

    Returns:
        Motion field (dx, dy) for each pixel
    """
    # Convert to grayscale
    gray_a = cv2.cvtColor(frame_a, cv2.COLOR_BGR2GRAY)
    gray_b = cv2.cvtColor(frame_b, cv2.COLOR_BGR2GRAY)

    # Calculate optical flow using Farneback method
    flow = cv2.calcOpticalFlowFarneback(
        gray_a, gray_b, None,
        pyr_scale=0.5, levels=3, winsize=15,
        iterations=3, poly_n=5, poly_sigma=1.2,
        flags=0
    )

    return flow


def _get_dominant_motion_angle(angle_field, magnitude_field):
    """
    Calculate dominant motion direction

    Args:
        angle_field: Field of motion angles
        magnitude_field: Field of motion magnitudes

    Returns:
        Dominant angle in radians
    """
    # Weight angles by magnitude
    weighted_x = np.sum(np.cos(angle_field) * magnitude_field)
    weighted_y = np.sum(np.sin(angle_field) * magnitude_field)

    return np.arctan2(weighted_y, weighted_x)


def _apply_adaptive_motion_blur(frame_a, frame_b, progress,
                                magnitude, angle, max_blur, samples):
    """
    Apply motion blur adaptively based on local motion

    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        magnitude: Motion magnitude field
        angle: Motion angle field
        max_blur: Maximum blur length
        samples: Number of blur samples

    Returns:
        Adaptively blurred frame
    """
    h, w = frame_a.shape[:2]

    # Quantize motion into regions
    num_regions = 8
    magnitude_levels = np.linspace(0, 1, num_regions + 1)

    # Blend frames first
    base_blend = alpha_blend(frame_a, frame_b, ease_in_out_cubic(progress))
    result = np.zeros_like(base_blend, dtype=np.float32)

    for i in range(num_regions):
        # Create mask for current motion level
        mask = ((magnitude >= magnitude_levels[i]) &
                (magnitude < magnitude_levels[i + 1]))

        if not np.any(mask):
            continue

        # Get average angle for this region
        region_angles = angle[mask]
        region_angle = np.median(region_angles) if len(region_angles) > 0 else 0

        # Calculate blur for this motion level
        blur_length = magnitude_levels[i] * max_blur

        if blur_length > 1:
            # Create directional kernel
            kernel = directional_kernel(blur_length, np.degrees(region_angle))

            # Apply blur
            blurred = cv2.filter2D(base_blend, -1, kernel)

            # Add to result with mask
            mask_3ch = np.stack([mask, mask, mask], axis=2)
            result += blurred * mask_3ch.astype(np.float32)
        else:
            # No blur for low motion
            mask_3ch = np.stack([mask, mask, mask], axis=2)
            result += base_blend * mask_3ch.astype(np.float32)

    return np.clip(result, 0, 255).astype(np.uint8)


def _fallback_directional_blur(frame_a, frame_b, progress, max_blur):
    """
    Fallback to simple directional blur

    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        max_blur: Maximum blur length

    Returns:
        Blurred frame
    """
    blur_intensity = np.sin(progress * np.pi)
    blur_length = max_blur * blur_intensity

    if blur_length > 1:
        # Horizontal blur as default
        kernel = directional_kernel(blur_length, 0)
        blurred_a = cv2.filter2D(frame_a, -1, kernel)
        blurred_b = cv2.filter2D(frame_b, -1, kernel)
        return alpha_blend(blurred_a, blurred_b, ease_in_out_cubic(progress))
    else:
        return alpha_blend(frame_a, frame_b, ease_in_out_cubic(progress))


def ai_blur_semantic(frame_a, frame_b, progress,
                    segmentation_model='sam',
                    blur_background=True,
                    max_blur=25):
    """
    Semantic blur that selectively blurs based on content understanding

    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        segmentation_model: Model for semantic segmentation
        blur_background: Blur background while keeping subjects sharp
        max_blur: Maximum blur amount

    Returns:
        Semantically blurred frame
    """
    p = clamp01(progress)

    try:
        # Perform semantic segmentation
        segments_a = _segment_frame(frame_a, segmentation_model)
        segments_b = _segment_frame(frame_b, segmentation_model)

        # Identify foreground/background
        if blur_background:
            # Blur background, keep foreground sharp
            mask_a = segments_a['foreground']
            mask_b = segments_b['foreground']
        else:
            # Blur foreground, keep background sharp
            mask_a = 1.0 - segments_a['foreground']
            mask_b = 1.0 - segments_b['foreground']

        # Calculate blur amount
        blur_amount = int(max_blur * np.sin(p * np.pi))
        if blur_amount % 2 == 0:
            blur_amount += 1

        # Apply selective blur
        if blur_amount > 1:
            blurred_a = cv2.GaussianBlur(frame_a, (blur_amount, blur_amount), blur_amount / 3)
            blurred_b = cv2.GaussianBlur(frame_b, (blur_amount, blur_amount), blur_amount / 3)

            # Composite with mask
            mask_a_3ch = np.stack([mask_a, mask_a, mask_a], axis=2)
            mask_b_3ch = np.stack([mask_b, mask_b, mask_b], axis=2)

            frame_a_comp = frame_a * mask_a_3ch + blurred_a * (1 - mask_a_3ch)
            frame_b_comp = frame_b * mask_b_3ch + blurred_b * (1 - mask_b_3ch)
        else:
            frame_a_comp = frame_a
            frame_b_comp = frame_b

        # Blend frames
        return alpha_blend(frame_a_comp.astype(np.uint8),
                          frame_b_comp.astype(np.uint8),
                          ease_in_out_cubic(p))

    except Exception as e:
        print(f"Semantic blur failed: {e}")
        # Fallback to depth-based blur
        return ai_blur_depth_based(frame_a, frame_b, p, max_blur=max_blur)


def _segment_frame(frame, model_type):
    """
    Segment frame into foreground/background

    Args:
        frame: Input frame
        model_type: Segmentation model type

    Returns:
        Dictionary with segmentation masks
    """
    # Placeholder for segmentation
    # Would use SAM, DeepLab, or similar
    h, w = frame.shape[:2]

    # Simple center-based segmentation as fallback
    center_x, center_y = w // 2, h // 2
    Y, X = np.ogrid[:h, :w]
    dist = np.sqrt((X - center_x)**2 + (Y - center_y)**2)
    max_dist = np.sqrt(center_x**2 + center_y**2)

    foreground = (dist < max_dist * 0.5).astype(np.float32)

    # Smooth the mask
    foreground = cv2.GaussianBlur(foreground, (21, 21), 10)

    return {
        'foreground': foreground,
        'background': 1.0 - foreground
    }


# Export functions
__all__ = [
    'ai_blur_depth_based',
    'ai_blur_motion_predicted',
    'ai_blur_semantic'
]