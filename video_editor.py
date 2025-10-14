"""
Video Editor with Transitions
Main module for applying transitions between video clips using MoviePy
"""

try:
    # Try newer MoviePy import
    from moviepy import VideoFileClip, VideoClip, concatenate_videoclips
except ImportError:
    # Fall back to older style
    try:
        from moviepy.editor import VideoFileClip, VideoClip, concatenate_videoclips
    except ImportError:
        # Try alternative imports
        import moviepy
        from moviepy.video.io.VideoFileClip import VideoFileClip
        from moviepy.video.VideoClip import VideoClip
        from moviepy.video.compositing.concatenate import concatenate_videoclips

import numpy as np
import transitions as T


# Map transition names to functions
TRANSITION_EFFECTS = {
    # Whip Pan variations
    "WhipPanLR": lambda a, b, p: T.whip_pan(a, b, p, 'left_to_right'),
    "WhipPanRL": lambda a, b, p: T.whip_pan(a, b, p, 'right_to_left'),
    "WhipPanTB": lambda a, b, p: T.whip_pan(a, b, p, 'top_to_bottom'),
    "WhipPanBT": lambda a, b, p: T.whip_pan(a, b, p, 'bottom_to_top'),
    
    # Flash variations
    "Flash": T.flash,
    "EnhancedFlash": T.enhanced_flash,
    "FlashExposure": T.flash_with_exposure,
    "StrobeFlash": T.strobe_flash,
    "ColoredFlash": T.colored_flash,
    
    # Swipe variations
    "SwipeLR": lambda a, b, p: T.swipe(a, b, p, 'left_to_right'),
    "SwipeRL": lambda a, b, p: T.swipe(a, b, p, 'right_to_left'),
    "SwipeTB": lambda a, b, p: T.swipe(a, b, p, 'top_to_bottom'),
    "SwipeBT": lambda a, b, p: T.swipe(a, b, p, 'bottom_to_top'),
    
    # Enhanced Swipe variations (broadcast quality)
    "EnhancedSwipeLR": lambda a, b, p: T.enhanced_swipe(a, b, p, 'left_to_right'),
    "EnhancedSwipeRL": lambda a, b, p: T.enhanced_swipe(a, b, p, 'right_to_left'),
    "EnhancedSwipeTB": lambda a, b, p: T.enhanced_swipe(a, b, p, 'top_to_bottom'),
    "EnhancedSwipeBT": lambda a, b, p: T.enhanced_swipe(a, b, p, 'bottom_to_top'),
    
    "DiagonalSwipe": T.diagonal_swipe,
    "CurtainSwipe": T.curtain_swipe,
    "IrisSwipe": T.iris_swipe,
    
    # Zoom variations
    "ZoomIn": lambda a, b, p: T.zoom_transition(a, b, p, 'in'),
    "ZoomOut": lambda a, b, p: T.zoom_transition(a, b, p, 'out'),
    "ZoomRotate": T.zoom_rotate_transition,
    "DollyZoom": T.dolly_zoom_transition,
    "CrashZoom": T.crash_zoom_transition,
    "LensZoom": T.lens_zoom_transition,
    
    # Edge Glitch variations
    "EdgeGlitch": T.edge_glitch,
    "Datamosh": T.datamosh_glitch,
    "ScanLines": T.scan_line_glitch,
    "DigitalCorruption": T.digital_corruption,
    
    # Spin variations
    "Spin": T.spin,
    "BarrelRoll": T.barrel_roll_spin,
    "MultiAxisSpin": T.multi_axis_spin,
    "SpiralSpin": T.spiral_spin,
    "TurbulentSpin": T.turbulent_spin,
    
    # Blur variations
    "DirectionalBlur": T.directional_blur_transition,
    "RadialBlur": T.radial_blur_transition,
    "BoxBlur": T.box_blur_transition,
    "GaussianBlur": T.gaussian_blur_transition,
    "TiltShiftBlur": T.tilt_shift_blur_transition,
    "LensBlur": T.lens_blur_transition,
    "SpiralBlur": T.spiral_blur_transition,

    # AI-Powered Depth Transitions
    "DepthPeel": T.depth_peel_transition,
    "DepthWarp": T.depth_warp_transition,
    "DepthParallax": T.depth_parallax_transition,

    # AI Seamless Blend Transitions
    "AISeamlessBlend": T.ai_seamless_blend,
    "AIMorph": T.ai_morph_transition,
    "AIStyleTransfer": T.ai_style_transfer,

    # AI-Enhanced Zoom Transitions
    "AIZoomSuperRes": T.ai_zoom_super_resolution,
    "AIZoomDepthAware": T.ai_zoom_depth_aware,

    # AI-Enhanced Blur Transitions
    "AIBlurDepth": T.ai_blur_depth_based,
    "AIBlurMotion": T.ai_blur_motion_predicted,
}


def create_transition_clip(clip_a, clip_b, effect_name, duration, **kwargs):
    """
    Create a transition clip between two video clips
    
    Args:
        clip_a: First MoviePy VideoFileClip
        clip_b: Second MoviePy VideoFileClip
        effect_name: Name of transition effect
        duration: Duration of transition in seconds
        **kwargs: Additional parameters for the transition
    
    Returns:
        VideoClip with the transition
    """
    if effect_name not in TRANSITION_EFFECTS:
        raise ValueError(f"Unknown transition effect: {effect_name}")
    
    transition_func = TRANSITION_EFFECTS[effect_name]
    w, h = clip_a.w, clip_a.h
    fps = clip_a.fps
    
    def make_frame(t):
        """Generate a frame at time t"""
        progress = t / duration
        
        # Get frames from both clips
        # Frame A from the end of clip A
        frame_a = clip_a.get_frame(clip_a.duration - duration + t)
        # Frame B from the beginning of clip B
        frame_b = clip_b.get_frame(t)
        
        # MoviePy frames are already uint8 in RGB format, convert to BGR for OpenCV
        frame_a_bgr = frame_a[:, :, ::-1]  # RGB to BGR
        frame_b_bgr = frame_b[:, :, ::-1]  # RGB to BGR
        
        # Apply transition
        result_bgr = transition_func(frame_a_bgr, frame_b_bgr, progress, **kwargs)
        
        # Convert back to RGB for MoviePy and ensure correct data type
        result_rgb = result_bgr[:, :, ::-1]  # BGR to RGB
        
        # Ensure result is in the correct format for MoviePy
        if result_rgb.dtype != np.uint8:
            result_rgb = np.clip(result_rgb, 0, 255).astype(np.uint8)
        
        return result_rgb
    
    # Create transition clip
    transition_clip = VideoClip(make_frame, duration=duration)
    transition_clip.fps = fps
    
    # Copy audio from appropriate source
    # Use crossfade for audio
    if clip_a.audio and clip_b.audio:
        try:
            from moviepy.audio.fx.all import audio_fadein, audio_fadeout
        except ImportError:
            from moviepy.audio.fx.audio_fadein import audio_fadein
            from moviepy.audio.fx.audio_fadeout import audio_fadeout
        audio_a = clip_a.audio.subclip(clip_a.duration - duration, clip_a.duration)
        audio_b = clip_b.audio.subclip(0, duration)
        audio_a = audio_fadeout(audio_a, duration)
        audio_b = audio_fadein(audio_b, duration)
        transition_clip = transition_clip.set_audio(audio_b)  # Or mix both
    
    return transition_clip


def stitch_videos(video_files, transitions, output_file,
                 trans_duration=0.75,
                 codec="libx264",
                 audio_codec="aac",
                 crf=18,
                 preset="medium"):
    """
    Stitch multiple videos together with transitions
    
    Args:
        video_files: List of input video file paths
        transitions: List of transition names (one less than video count)
        output_file: Output file path
        trans_duration: Duration of each transition in seconds
        codec: Video codec
        audio_codec: Audio codec
        crf: Constant Rate Factor for quality
        preset: Encoding preset
    
    Returns:
        None (saves video to output_file)
    """
    if len(transitions) != len(video_files) - 1:
        raise ValueError(f"Need {len(video_files)-1} transitions for {len(video_files)} videos")
    
    print(f"Loading {len(video_files)} video files...")
    clips = [VideoFileClip(f) for f in video_files]
    
    # Build final timeline
    output_clips = []
    
    for i in range(len(clips)):
        if i == 0:
            # First clip - trim end for transition
            if len(clips) > 1:
                clip = clips[i].subclip(0, clips[i].duration - trans_duration)
            else:
                clip = clips[i]
            output_clips.append(clip)
        
        elif i == len(clips) - 1:
            # Last clip - trim beginning for transition
            transition = create_transition_clip(
                clips[i-1], clips[i],
                transitions[i-1],
                trans_duration
            )
            output_clips.append(transition)
            
            clip = clips[i].subclip(trans_duration, clips[i].duration)
            output_clips.append(clip)
        
        else:
            # Middle clips - trim both ends
            transition = create_transition_clip(
                clips[i-1], clips[i],
                transitions[i-1],
                trans_duration
            )
            output_clips.append(transition)
            
            clip = clips[i].subclip(trans_duration, clips[i].duration - trans_duration)
            output_clips.append(clip)
    
    print(f"Concatenating {len(output_clips)} clips...")
    final = concatenate_videoclips(output_clips, method="compose")
    
    print(f"Writing video to {output_file}...")
    final.write_videofile(
        output_file,
        codec=codec,
        audio_codec=audio_codec,
        preset=preset,
        ffmpeg_params=["-crf", str(crf), "-pix_fmt", "yuv420p"]
    )
    
    # Clean up
    for clip in clips:
        clip.close()
    final.close()
    
    print(f"✓ Video saved to {output_file}")


def preview_transition(video1, video2, transition, duration=1.0, preview_file="preview.mp4"):
    """
    Preview a single transition between two videos
    
    Args:
        video1: Path to first video
        video2: Path to second video
        transition: Transition name
        duration: Transition duration
        preview_file: Output preview file
    """
    print(f"Creating preview of {transition} transition...")
    
    clip1 = VideoFileClip(video1)
    clip2 = VideoFileClip(video2)
    
    # Get last 2 seconds of clip1 and first 2 seconds of clip2
    preview_duration = 2.0
    
    clip1_segment = clip1.subclip(
        max(0, clip1.duration - preview_duration - duration),
        clip1.duration - duration
    )
    
    transition_clip = create_transition_clip(clip1, clip2, transition, duration)
    
    clip2_segment = clip2.subclip(
        duration,
        min(clip2.duration, duration + preview_duration)
    )
    
    # Concatenate
    preview = concatenate_videoclips([clip1_segment, transition_clip, clip2_segment])
    
    # Write preview
    preview.write_videofile(preview_file, codec="libx264", preset="ultrafast")
    
    # Clean up
    clip1.close()
    clip2.close()
    preview.close()
    
    print(f"✓ Preview saved to {preview_file}")


# Convenience function for common use cases
def apply_single_transition(video1, video2, output, transition="ZoomIn", duration=0.75):
    """
    Apply a single transition between two videos
    
    Args:
        video1: Path to first video
        video2: Path to second video  
        output: Output file path
        transition: Transition name
        duration: Transition duration in seconds
    """
    stitch_videos([video1, video2], [transition], output, trans_duration=duration)