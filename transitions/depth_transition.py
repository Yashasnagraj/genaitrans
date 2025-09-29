"""
Depth-Based Transition Effects
Creates 3D-aware transitions using depth maps for realistic peeling and warping
"""

import numpy as np
import cv2
from .utils import (
    ease_in_out_cubic, ease_in_cubic, ease_out_cubic,
    clamp01, alpha_blend, translate
)


def estimate_depth_map(frame, method='gradient'):
    """
    Estimate or simulate a depth map for a frame

    Args:
        frame: Input frame (numpy array BGR)
        method: Depth estimation method ('gradient', 'center', 'edges')

    Returns:
        Depth map as grayscale numpy array (0-255)
    """
    h, w = frame.shape[:2]

    if method == 'gradient':
        # Simple radial gradient depth map (center is closer)
        center_x, center_y = w // 2, h // 2
        Y, X = np.ogrid[:h, :w]
        dist_from_center = np.sqrt((X - center_x)**2 + (Y - center_y)**2)
        max_dist = np.sqrt(center_x**2 + center_y**2)
        depth_map = (1.0 - dist_from_center / max_dist) * 255

    elif method == 'center':
        # Center-weighted depth map
        depth_map = np.zeros((h, w), dtype=np.float32)
        cv2.circle(depth_map, (w//2, h//2), min(w, h)//3, 255, -1)
        depth_map = cv2.GaussianBlur(depth_map, (99, 99), 0)

    elif method == 'edges':
        # Edge-based depth estimation (edges are closer)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        depth_map = cv2.dilate(edges, None, iterations=5)
        depth_map = cv2.GaussianBlur(depth_map, (21, 21), 0)
        depth_map = 255 - depth_map  # Invert so edges are farther

    else:
        # Uniform depth
        depth_map = np.ones((h, w), dtype=np.float32) * 128

    return depth_map.astype(np.uint8)


def load_depth_map(depth_path, target_size):
    """
    Load a pre-computed depth map from file

    Args:
        depth_path: Path to depth map image
        target_size: Target (width, height) tuple

    Returns:
        Depth map resized to target dimensions
    """
    depth_map = cv2.imread(depth_path, cv2.IMREAD_GRAYSCALE)
    if depth_map is None:
        return None
    return cv2.resize(depth_map, target_size)


def calculate_depth_displacement(depth_map, progress, direction='left', max_shift=100):
    """
    Calculate pixel displacement based on depth and progress

    Args:
        depth_map: Grayscale depth map (0-255)
        progress: Transition progress (0-1)
        direction: Movement direction
        max_shift: Maximum pixel displacement

    Returns:
        Displacement map (dx, dy) for each pixel
    """
    h, w = depth_map.shape
    normalized_depth = depth_map.astype(np.float32) / 255.0

    # Calculate base displacement magnitude
    # Closer objects (higher depth values) move more
    displacement_magnitude = normalized_depth * max_shift * progress

    # Create displacement vectors based on direction
    if direction == 'left':
        dx = -displacement_magnitude
        dy = np.zeros_like(dx)
    elif direction == 'right':
        dx = displacement_magnitude
        dy = np.zeros_like(dx)
    elif direction == 'up':
        dx = np.zeros_like(displacement_magnitude)
        dy = -displacement_magnitude
    elif direction == 'down':
        dx = np.zeros_like(displacement_magnitude)
        dy = displacement_magnitude
    elif direction == 'outward':
        # Radial outward displacement
        center_x, center_y = w // 2, h // 2
        Y, X = np.ogrid[:h, :w]
        angle = np.arctan2(Y - center_y, X - center_x)
        dx = displacement_magnitude * np.cos(angle)
        dy = displacement_magnitude * np.sin(angle)
    elif direction == 'inward':
        # Radial inward displacement
        center_x, center_y = w // 2, h // 2
        Y, X = np.ogrid[:h, :w]
        angle = np.arctan2(Y - center_y, X - center_x)
        dx = -displacement_magnitude * np.cos(angle)
        dy = -displacement_magnitude * np.sin(angle)
    else:
        dx = dy = np.zeros_like(displacement_magnitude)

    return dx, dy


def warp_by_depth(frame, depth_map, progress, direction='left', max_shift=100):
    """
    Warp frame based on depth map and progress

    Args:
        frame: Input frame to warp
        depth_map: Depth map for the frame
        progress: Transition progress
        direction: Warp direction
        max_shift: Maximum displacement

    Returns:
        Warped frame
    """
    h, w = frame.shape[:2]

    # Calculate displacement
    dx, dy = calculate_depth_displacement(depth_map, progress, direction, max_shift)

    # Create mesh grid
    x, y = np.meshgrid(np.arange(w), np.arange(h))

    # Apply displacement
    map_x = (x + dx).astype(np.float32)
    map_y = (y + dy).astype(np.float32)

    # Remap the image
    warped = cv2.remap(frame, map_x, map_y,
                       interpolation=cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REPLICATE)

    return warped


def depth_peel_transition(frame_a, frame_b, progress,
                         direction='left',
                         max_shift=150,
                         depth_method='gradient',
                         depth_threshold=None,
                         use_motion_blur=True):
    """
    Create a depth-based peel transition between two frames

    Args:
        frame_a: First frame (numpy array BGR)
        frame_b: Second frame (numpy array BGR)
        progress: Transition progress (0.0 to 1.0)
        direction: Peel direction ('left', 'right', 'up', 'down', 'outward', 'inward')
        max_shift: Maximum pixel displacement
        depth_method: Method for depth estimation
        depth_threshold: Optional depth threshold for masking
        use_motion_blur: Apply motion blur to moving elements

    Returns:
        Blended frame with depth peel effect
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]

    # Use eased progress for smoother animation
    eased_p = ease_in_out_cubic(p)

    # Get or estimate depth maps
    depth_a = estimate_depth_map(frame_a, depth_method)
    depth_b = estimate_depth_map(frame_b, depth_method)

    if p < 0.5:
        # First half: Peel away frame A
        peel_progress = p * 2  # 0 to 1 for first half
        warped_a = warp_by_depth(frame_a, depth_a, peel_progress, direction, max_shift)

        # Apply motion blur if requested
        if use_motion_blur and peel_progress > 0.1:
            blur_kernel_size = int(peel_progress * 15) * 2 + 1
            if direction in ['left', 'right']:
                kernel = np.zeros((1, blur_kernel_size))
                kernel[0, :] = 1.0 / blur_kernel_size
                warped_a = cv2.filter2D(warped_a, -1, kernel)
            elif direction in ['up', 'down']:
                kernel = np.zeros((blur_kernel_size, 1))
                kernel[:, 0] = 1.0 / blur_kernel_size
                warped_a = cv2.filter2D(warped_a, -1, kernel)

        # Create depth-based alpha mask for revealing B
        alpha_mask = (depth_a.astype(np.float32) / 255.0) * peel_progress
        if depth_threshold is not None:
            alpha_mask = np.where(depth_a > depth_threshold, alpha_mask, 0)

        result = alpha_blend(frame_b, warped_a, 1.0 - alpha_mask)

    else:
        # Second half: Settle frame B
        reveal_progress = (p - 0.5) * 2  # 0 to 1 for second half

        # Inverse warp for frame B settling in
        inverse_direction_map = {
            'left': 'right', 'right': 'left',
            'up': 'down', 'down': 'up',
            'outward': 'inward', 'inward': 'outward'
        }
        inverse_direction = inverse_direction_map.get(direction, direction)

        warped_b = warp_by_depth(frame_b, depth_b, 1.0 - reveal_progress,
                                 inverse_direction, max_shift * 0.7)

        result = warped_b

    return result


def depth_warp_transition(frame_a, frame_b, progress,
                         warp_intensity=0.3,
                         depth_method='gradient',
                         perspective_effect=True):
    """
    Create a depth-based warping transition with 3D perspective

    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        warp_intensity: Intensity of the warp effect
        depth_method: Method for depth estimation
        perspective_effect: Apply perspective transformation

    Returns:
        Frame with depth warp effect
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]

    # Get depth maps
    depth_a = estimate_depth_map(frame_a, depth_method)
    depth_b = estimate_depth_map(frame_b, depth_method)

    # Calculate warp amount based on progress
    warp_amount = np.sin(p * np.pi) * warp_intensity

    if perspective_effect:
        # Create perspective transformation
        src_points = np.float32([[0, 0], [w, 0], [w, h], [0, h]])

        # Distort corners based on depth and progress
        offset = int(w * warp_amount)

        if p < 0.5:
            # Warp frame A with perspective
            avg_depth_corners = [
                np.mean(depth_a[0:h//4, 0:w//4]),
                np.mean(depth_a[0:h//4, 3*w//4:w]),
                np.mean(depth_a[3*h//4:h, 3*w//4:w]),
                np.mean(depth_a[3*h//4:h, 0:w//4])
            ]

            dst_points = np.float32([
                [offset * (avg_depth_corners[0]/255), offset * (avg_depth_corners[0]/255)],
                [w - offset * (avg_depth_corners[1]/255), offset * (avg_depth_corners[1]/255)],
                [w - offset * (avg_depth_corners[2]/255), h - offset * (avg_depth_corners[2]/255)],
                [offset * (avg_depth_corners[3]/255), h - offset * (avg_depth_corners[3]/255)]
            ])

            M = cv2.getPerspectiveTransform(src_points, dst_points)
            warped_a = cv2.warpPerspective(frame_a, M, (w, h))
            warped_b = frame_b

        else:
            # Warp frame B with inverse perspective
            warped_a = frame_a

            avg_depth_corners = [
                np.mean(depth_b[0:h//4, 0:w//4]),
                np.mean(depth_b[0:h//4, 3*w//4:w]),
                np.mean(depth_b[3*h//4:h, 3*w//4:w]),
                np.mean(depth_b[3*h//4:h, 0:w//4])
            ]

            offset = int(w * warp_amount * (1 - (p - 0.5) * 2))
            dst_points = np.float32([
                [offset * (avg_depth_corners[0]/255), offset * (avg_depth_corners[0]/255)],
                [w - offset * (avg_depth_corners[1]/255), offset * (avg_depth_corners[1]/255)],
                [w - offset * (avg_depth_corners[2]/255), h - offset * (avg_depth_corners[2]/255)],
                [offset * (avg_depth_corners[3]/255), h - offset * (avg_depth_corners[3]/255)]
            ])

            M = cv2.getPerspectiveTransform(dst_points, src_points)
            warped_b = cv2.warpPerspective(frame_b, M, (w, h))
    else:
        warped_a = frame_a
        warped_b = frame_b

    # Blend based on progress
    return alpha_blend(warped_a, warped_b, p)


def depth_parallax_transition(frame_a, frame_b, progress,
                             num_layers=3,
                             max_shift=100,
                             direction='left'):
    """
    Create a multi-layer parallax transition based on depth

    Args:
        frame_a: First frame
        frame_b: Second frame
        progress: Transition progress
        num_layers: Number of depth layers
        max_shift: Maximum shift for closest layer
        direction: Shift direction

    Returns:
        Frame with parallax effect
    """
    p = clamp01(progress)
    h, w = frame_a.shape[:2]

    # Get depth maps
    depth_a = estimate_depth_map(frame_a, 'gradient')
    depth_b = estimate_depth_map(frame_b, 'gradient')

    # Create layer masks based on depth quantization
    depth_levels = np.linspace(0, 255, num_layers + 1)

    result = np.zeros_like(frame_a)

    for i in range(num_layers):
        # Create mask for this depth layer
        mask_a = ((depth_a >= depth_levels[i]) &
                  (depth_a < depth_levels[i + 1])).astype(np.float32)
        mask_b = ((depth_b >= depth_levels[i]) &
                  (depth_b < depth_levels[i + 1])).astype(np.float32)

        # Calculate shift for this layer (farther layers move less)
        layer_shift = max_shift * (1.0 - i / num_layers) * p

        # Shift the layers
        if direction == 'left':
            shift_x, shift_y = -layer_shift, 0
        elif direction == 'right':
            shift_x, shift_y = layer_shift, 0
        elif direction == 'up':
            shift_x, shift_y = 0, -layer_shift
        else:  # down
            shift_x, shift_y = 0, layer_shift

        # Apply shift to frame A layers (moving out)
        if p < 0.5:
            shifted_a = translate(frame_a, shift_x * 2 * p, shift_y * 2 * p)
            layer_a = shifted_a * mask_a[..., np.newaxis]
            layer_b = frame_b * mask_b[..., np.newaxis] * (p * 2)
        else:
            # Apply shift to frame B layers (moving in)
            shifted_b = translate(frame_b, shift_x * 2 * (1-p), shift_y * 2 * (1-p))
            layer_a = frame_a * mask_a[..., np.newaxis] * (2 * (1-p))
            layer_b = shifted_b * mask_b[..., np.newaxis]

        # Combine layers
        result = result + layer_a + layer_b

    # Normalize and ensure proper range
    result = np.clip(result, 0, 255).astype(np.uint8)

    # Final blend for smoothness
    return alpha_blend(frame_a, result, p) if p < 0.5 else alpha_blend(result, frame_b, (p - 0.5) * 2)


# Export functions for video_editor.py
__all__ = [
    'depth_peel_transition',
    'depth_warp_transition',
    'depth_parallax_transition',
    'estimate_depth_map',
    'load_depth_map'
]