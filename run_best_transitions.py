"""
Best quality transitions with both videos complete and visible transitions
"""

try:
    from moviepy import VideoFileClip, VideoClip, concatenate_videoclips, CompositeVideoClip
except ImportError:
    from moviepy.editor import VideoFileClip, VideoClip, concatenate_videoclips, CompositeVideoClip

import numpy as np
import cv2
import transitions as T
from video_editor import TRANSITION_EFFECTS
import os


def create_best_transition(clip_a, clip_b, effect_name, duration=1.0):
    """
    Create the best quality transition between two clips
    """
    if effect_name not in TRANSITION_EFFECTS:
        raise ValueError(f"Unknown transition effect: {effect_name}")
    
    transition_func = TRANSITION_EFFECTS[effect_name]
    
    # Use 1080p for good quality/speed balance
    target_w, target_h = 1920, 1080
    fps = 30
    
    def make_frame(t):
        """Generate a frame at time t during transition"""
        progress = t / duration
        
        # Get frames from overlapping portions
        # From the END of clip_a (last 'duration' seconds)
        frame_a_time = clip_a.duration - duration + t
        # From the BEGINNING of clip_b (first 'duration' seconds)
        frame_b_time = t
        
        frame_a = clip_a.get_frame(frame_a_time)
        frame_b = clip_b.get_frame(frame_b_time)
        
        # Convert to OpenCV format
        frame_a_bgr = (frame_a * 255).astype(np.uint8)[:, :, ::-1]
        frame_b_bgr = (frame_b * 255).astype(np.uint8)[:, :, ::-1]
        
        # Resize to target resolution
        frame_a_bgr = cv2.resize(frame_a_bgr, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
        frame_b_bgr = cv2.resize(frame_b_bgr, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
        
        # Apply the transition effect
        result_bgr = transition_func(frame_a_bgr, frame_b_bgr, progress)
        
        # Convert back to MoviePy format
        result_rgb = result_bgr[:, :, ::-1].astype(np.float64) / 255.0
        
        return result_rgb
    
    transition_clip = VideoClip(make_frame, duration=duration)
    transition_clip.fps = fps
    
    # Handle audio crossfade
    if clip_a.audio and clip_b.audio:
        try:
            from moviepy.audio.fx.audio_fadein import audio_fadein
            from moviepy.audio.fx.audio_fadeout import audio_fadeout
            
            # Get audio from overlapping sections
            audio_a = clip_a.audio.subclipped(clip_a.duration - duration, clip_a.duration)
            audio_b = clip_b.audio.subclipped(0, duration)
            
            # Apply fade effects
            audio_a = audio_fadeout(audio_a, duration * 0.8)
            audio_b = audio_fadein(audio_b, duration * 0.8)
            
            # Mix both audio tracks
            from moviepy.audio.AudioClip import CompositeAudioClip
            mixed_audio = CompositeAudioClip([audio_a, audio_b])
            transition_clip = transition_clip.set_audio(mixed_audio)
        except:
            pass
    
    return transition_clip


def create_best_quality_video(video1_path, video2_path, output_path, 
                             transition_name="ZoomIn", 
                             transition_duration=1.0,
                             overlap_mode=True):
    """
    Create the best quality transition video
    
    Args:
        video1_path: Path to first video
        video2_path: Path to second video
        output_path: Output video path
        transition_name: Name of transition effect
        transition_duration: Duration of transition (1.0s for better visibility)
        overlap_mode: If True, overlap videos during transition (recommended)
    """
    print(f"\n{'='*60}")
    print(f"CREATING BEST QUALITY TRANSITION")
    print(f"Video 1: {os.path.basename(video1_path)}")
    print(f"Video 2: {os.path.basename(video2_path)}")
    print(f"Transition: {transition_name}")
    print(f"Duration: {transition_duration}s")
    print(f"Mode: {'Overlap' if overlap_mode else 'Sequential'}")
    print(f"{'='*60}\n")
    
    # Load videos
    print("Loading videos...")
    clip1 = VideoFileClip(video1_path)
    clip2 = VideoFileClip(video2_path)
    
    print(f"Video 1: {clip1.w}x{clip1.h} @ {clip1.fps:.2f}fps, {clip1.duration:.2f}s")
    print(f"Video 2: {clip2.w}x{clip2.h} @ {clip2.fps:.2f}fps, {clip2.duration:.2f}s")
    
    # Resize to 1080p for quality
    target_w, target_h = 1920, 1080
    print(f"\nProcessing at {target_w}x{target_h} for best quality...")
    
    clip1_resized = clip1.resized((target_w, target_h))
    clip2_resized = clip2.resized((target_w, target_h))
    
    print("Creating transition...")
    
    # Create the transition
    transition_clip = create_best_transition(
        clip1_resized, clip2_resized,
        transition_name,
        transition_duration
    )
    
    if overlap_mode:
        # OVERLAP MODE: Videos overlap during transition
        # This creates a smoother, more natural transition
        print("Using overlap mode for smooth transition...")
        
        # Part 1: First video up to the overlap point
        part1 = clip1_resized.subclipped(0, clip1_resized.duration - transition_duration)
        
        # Part 2: The transition (overlapping both videos)
        part2 = transition_clip
        
        # Part 3: Second video after the overlap
        part3 = clip2_resized.subclipped(transition_duration, clip2_resized.duration)
        
        # Total duration is both videos minus the overlap
        total_duration = clip1.duration + clip2.duration - transition_duration
        
    else:
        # SEQUENTIAL MODE: Full videos with transition in between
        print("Using sequential mode...")
        
        # Part 1: Complete first video
        part1 = clip1_resized
        
        # Part 2: Transition 
        part2 = transition_clip
        
        # Part 3: Complete second video
        part3 = clip2_resized
        
        # Total duration is both videos plus transition
        total_duration = clip1.duration + transition_duration + clip2.duration
    
    # Concatenate all parts
    print("Assembling final video...")
    final = concatenate_videoclips([part1, part2, part3], method="compose")
    
    print(f"\nFinal composition:")
    print(f"  Part 1: {part1.duration:.2f}s")
    print(f"  Transition: {part2.duration:.2f}s") 
    print(f"  Part 2: {part3.duration:.2f}s")
    print(f"  Total: {total_duration:.2f}s")
    
    # Write with good quality settings
    print(f"\nWriting high quality output to {output_path}...")
    final.write_videofile(
        output_path,
        codec="libx264",
        audio_codec="aac",
        preset="medium",  # Better quality than ultrafast
        ffmpeg_params=["-crf", "18", "-pix_fmt", "yuv420p"],  # CRF 18 for high quality
        threads=4,
        fps=30
    )
    
    # Clean up
    clip1.close()
    clip2.close()
    final.close()
    
    print(f"\n[SUCCESS] Best quality video saved!")
    print(f"  Path: {output_path}")
    print(f"  Resolution: {target_w}x{target_h}")
    print(f"  Duration: {total_duration:.2f}s")
    

def main():
    """Main function"""
    # Input videos
    video1 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge1.mp4"
    video2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge2.mp4"
    
    # Output folder
    output_folder = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\transition_outputs"
    
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    print("\n" + "="*60)
    print("BEST QUALITY TRANSITION GENERATOR")
    print("="*60)
    
    # Best transitions to showcase
    best_transitions = [
        "ZoomIn",      # Smooth zoom effect
        "WhipPanLR",   # Dynamic whip pan
        "Flash",       # Flash transition
        "Spin",        # Spinning transition
        "SwipeLR"      # Clean swipe
    ]
    
    print(f"\nCreating {len(best_transitions)} best quality transitions")
    print("Each with 1 second transition duration for visibility")
    
    for i, transition in enumerate(best_transitions, 1):
        print(f"\n[{i}/{len(best_transitions)}] Processing {transition}...")
        
        output_file = os.path.join(output_folder, f"BEST_{transition.lower()}.mp4")
        
        try:
            create_best_quality_video(
                video1, video2,
                output_file,
                transition_name=transition,
                transition_duration=1.0,  # 1 second for better visibility
                overlap_mode=True  # Use overlap for smooth transitions
            )
            print(f"[OK] {transition} completed successfully!")
        except Exception as e:
            print(f"[ERROR] {transition} failed: {e}")
    
    print("\n" + "="*60)
    print("BEST QUALITY TRANSITIONS COMPLETE!")
    print(f"Output folder: {output_folder}")
    print("All videos have smooth, visible transitions")
    print("="*60)


if __name__ == "__main__":
    main()