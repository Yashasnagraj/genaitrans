"""
Video Transitions Package
Professional video transition effects using OpenCV and NumPy
"""

# Import all transition functions
from .whip_pan import (
    whip_pan, 
    whip_pan_advanced,
    create_whip_pan_sequence
)

from .flash import (
    flash,
    enhanced_flash,
    flash_with_exposure,
    strobe_flash,
    colored_flash,
    create_flash_sequence
)

from .swipe import (
    swipe,
    enhanced_swipe,
    diagonal_swipe,
    curtain_swipe,
    iris_swipe,
    create_swipe_sequence
)

from .zoom import (
    zoom_transition,
    zoom_rotate_transition,
    dolly_zoom_transition,
    crash_zoom_transition,
    lens_zoom_transition,
    create_zoom_sequence
)

from .edge_glitch import (
    edge_glitch,
    datamosh_glitch,
    scan_line_glitch,
    digital_corruption,
    create_edge_glitch_sequence
)

from .spin import (
    spin,
    barrel_roll_spin,
    multi_axis_spin,
    spiral_spin,
    turbulent_spin,
    create_spin_sequence
)

from .blur import (
    directional_blur_transition,
    radial_blur_transition,
    box_blur_transition,
    gaussian_blur_transition,
    tilt_shift_blur_transition,
    lens_blur_transition,
    spiral_blur_transition,
    create_blur_sequence
)

# Import AI-powered transitions
from .depth_transition import (
    depth_peel_transition,
    depth_warp_transition,
    depth_parallax_transition,
    estimate_depth_map,
    load_depth_map
)

from .ai_seamless_blend import (
    ai_seamless_blend,
    ai_morph_transition,
    ai_style_transfer,
    AITransitionSequence
)

# Import AI-enhanced transitions
from .ai_enhanced_zoom import (
    ai_zoom_super_resolution,
    ai_zoom_depth_aware
)

from .ai_enhanced_blur import (
    ai_blur_depth_based,
    ai_blur_motion_predicted
)

# Export utility functions
from .utils import (
    ease_in_cubic,
    ease_out_cubic,
    ease_in_out_cubic,
    ease_in_quint,
    ease_out_quint,
    ease_in_out_quint,
    clamp01,
    alpha_blend,
    multi_sample_blend
)

__all__ = [
    # Whip Pan
    'whip_pan',
    'whip_pan_advanced',
    'create_whip_pan_sequence',
    
    # Flash
    'flash',
    'flash_with_exposure',
    'strobe_flash',
    'colored_flash',
    'create_flash_sequence',
    
    # Swipe
    'swipe',
    'diagonal_swipe',
    'curtain_swipe',
    'iris_swipe',
    'create_swipe_sequence',
    
    # Zoom
    'zoom_transition',
    'zoom_rotate_transition',
    'dolly_zoom_transition',
    'crash_zoom_transition',
    'lens_zoom_transition',
    'create_zoom_sequence',
    
    # Edge Glitch
    'edge_glitch',
    'datamosh_glitch',
    'scan_line_glitch',
    'digital_corruption',
    'create_edge_glitch_sequence',
    
    # Spin
    'spin',
    'barrel_roll_spin',
    'multi_axis_spin',
    'spiral_spin',
    'turbulent_spin',
    'create_spin_sequence',
    
    # Blur
    'directional_blur_transition',
    'radial_blur_transition',
    'box_blur_transition',
    'gaussian_blur_transition',
    'tilt_shift_blur_transition',
    'lens_blur_transition',
    'spiral_blur_transition',
    'create_blur_sequence',
    
    # AI Depth Transitions
    'depth_peel_transition',
    'depth_warp_transition',
    'depth_parallax_transition',
    'estimate_depth_map',
    'load_depth_map',
    
    # AI Seamless Blend
    'ai_seamless_blend',
    'ai_morph_transition',
    'ai_style_transfer',
    'AITransitionSequence',
    
    # AI Enhanced Zoom
    'ai_zoom_super_resolution',
    'ai_zoom_depth_aware',
    
    # AI Enhanced Blur
    'ai_blur_depth_based',
    'ai_blur_motion_predicted',
    
    # Utils
    'ease_in_cubic',
    'ease_out_cubic',
    'ease_in_out_cubic',
    'ease_in_quint',
    'ease_out_quint',
    'ease_in_out_quint',
    'clamp01',
    'alpha_blend',
    'multi_sample_blend'
]

# Version info
__version__ = '1.0.0'
__author__ = 'Video Transitions Library'