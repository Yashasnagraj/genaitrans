"""
Fast transition script with lower resolution processing
Processes at 720p for speed, then optionally upscales final output
"""

try:
    from moviepy import VideoFileClip, VideoClip, concatenate_videoclips
except ImportError:
    from moviepy.editor import VideoFileClip, VideoClip, concatenate_videoclips

import numpy as np
import cv2
import transitions as T
from video_editor import TRANSITION_EFFECTS
import os


def resize_frame_to_match(frame, target_width, target_height):
    """Resize frame to match target dimensions"""
    return cv2.resize(frame, (target_width, target_height), interpolation=cv2.INTER_LINEAR)


def create_transition_clip_fast(clip_a, clip_b, effect_name, duration, target_res=(1280, 720)):
    """
    Create a transition clip at lower resolution for faster processing
    
    Args:
        clip_a: First MoviePy VideoFileClip
        clip_b: Second MoviePy VideoFileClip
        effect_name: Name of transition effect
        duration: Duration of transition in seconds
        target_res: Target resolution for processing (width, height)
    
    Returns:
        VideoClip with the transition
    """
    if effect_name not in TRANSITION_EFFECTS:
        raise ValueError(f"Unknown transition effect: {effect_name}")
    
    transition_func = TRANSITION_EFFECTS[effect_name]
    
    # Use specified target resolution
    target_w, target_h = target_res
    fps = 30  # Use standard 30fps for faster processing
    
    print(f"  Processing at: {target_w}x{target_h} @ {fps}fps")
    
    def make_frame(t):
        """Generate a frame at time t"""
        progress = t / duration
        
        # Get frames from both clips
        frame_a = clip_a.get_frame(clip_a.duration - duration + t)
        frame_b = clip_b.get_frame(t)
        
        # Convert from RGB float to BGR uint8
        frame_a_bgr = (frame_a * 255).astype(np.uint8)[:, :, ::-1]
        frame_b_bgr = (frame_b * 255).astype(np.uint8)[:, :, ::-1]
        
        # Resize to target resolution
        frame_a_bgr = resize_frame_to_match(frame_a_bgr, target_w, target_h)
        frame_b_bgr = resize_frame_to_match(frame_b_bgr, target_w, target_h)
        
        # Apply transition
        result_bgr = transition_func(frame_a_bgr, frame_b_bgr, progress)
        
        # Convert back to RGB float
        result_rgb = result_bgr[:, :, ::-1].astype(np.float64) / 255.0
        
        return result_rgb
    
    # Create transition clip
    transition_clip = VideoClip(make_frame, duration=duration)
    transition_clip.fps = fps
    
    # Handle audio
    if clip_a.audio and clip_b.audio:
        try:
            from moviepy.audio.fx.audio_fadein import audio_fadein
            from moviepy.audio.fx.audio_fadeout import audio_fadeout
            
            audio_a = clip_a.audio.subclipped(clip_a.duration - duration, clip_a.duration)
            audio_b = clip_b.audio.subclipped(0, duration)
            audio_a = audio_fadeout(audio_a, duration)
            audio_b = audio_fadein(audio_b, duration)
            transition_clip = transition_clip.set_audio(audio_b)
        except:
            pass
    
    return transition_clip


def apply_transition_fast(video1_path, video2_path, output_path, 
                         transition_name="ZoomIn", duration=0.75,
                         process_res=(1280, 720), output_res=None):
    """
    Apply transition with fast processing at lower resolution
    
    Args:
        video1_path: Path to first video
        video2_path: Path to second video
        output_path: Output video path
        transition_name: Name of transition effect
        duration: Duration of transition in seconds
        process_res: Resolution for processing (width, height)
        output_res: Final output resolution (None = use process_res)
    """
    print(f"\n{'='*60}")
    print(f"FAST TRANSITION PROCESSING")
    print(f"Video 1: {os.path.basename(video1_path)}")
    print(f"Video 2: {os.path.basename(video2_path)}")
    print(f"Transition: {transition_name}")
    print(f"Duration: {duration}s")
    print(f"Processing at: {process_res[0]}x{process_res[1]}")
    print(f"{'='*60}\n")
    
    # Load videos
    print("Loading videos...")
    clip1 = VideoFileClip(video1_path)
    clip2 = VideoFileClip(video2_path)
    
    print(f"Original Video 1: {clip1.w}x{clip1.h} @ {clip1.fps:.2f}fps, {clip1.duration:.2f}s")
    print(f"Original Video 2: {clip2.w}x{clip2.h} @ {clip2.fps:.2f}fps, {clip2.duration:.2f}s")
    
    # Resize clips to processing resolution
    target_w, target_h = process_res
    
    print(f"\nResizing to {target_w}x{target_h} for processing...")
    clip1_resized = clip1.resized((target_w, target_h))
    clip2_resized = clip2.resized((target_w, target_h))
    
    # Also reduce fps for faster processing
    clip1_resized.fps = 30
    clip2_resized.fps = 30
    
    print(f"Creating transition overlay...")
    
    # Create the transition clip
    transition_clip = create_transition_clip_fast(
        clip1_resized, clip2_resized,
        transition_name,
        duration,
        target_res=process_res
    )
    
    # Build the complete video
    print("Assembling video...")
    
    # Part 1: Video 1 up to transition
    part1 = clip1_resized.subclipped(0, clip1_resized.duration - duration)
    
    # Part 2: The transition
    part2 = transition_clip
    
    # Part 3: Video 2 after transition
    part3 = clip2_resized.subclipped(duration, clip2_resized.duration)
    
    # Concatenate all parts
    final = concatenate_videoclips([part1, part2, part3], method="compose")
    
    total_duration = part1.duration + part2.duration + part3.duration
    print(f"\nFinal composition:")
    print(f"  Video 1: {part1.duration:.2f}s")
    print(f"  Transition: {part2.duration:.2f}s")
    print(f"  Video 2: {part3.duration:.2f}s")
    print(f"  Total: {total_duration:.2f}s")
    
    # Optionally resize to final output resolution
    if output_res and output_res != process_res:
        print(f"\nUpscaling to final resolution: {output_res[0]}x{output_res[1]}")
        final = final.resized(output_res)
    
    # Write the output with faster settings
    print(f"\nWriting to {output_path}...")
    final.write_videofile(
        output_path,
        codec="libx264",
        audio_codec="aac",
        preset="ultrafast",  # Fastest encoding preset
        ffmpeg_params=["-crf", "23"],  # Slightly lower quality for speed
        threads=4,
        fps=30  # Standard fps
    )
    
    # Clean up
    clip1.close()
    clip2.close()
    final.close()
    
    print(f"\n[SUCCESS] Video saved to: {output_path}")
    print(f"  Resolution: {process_res[0]}x{process_res[1]}")
    print(f"  Duration: {total_duration:.2f}s")
    print(f"  Both videos are COMPLETE in the output!")
    

def batch_process_transitions(video1_path, video2_path, output_folder, 
                             transitions_list=None, duration=0.75):
    """
    Process multiple transitions quickly
    """
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    if transitions_list is None:
        transitions_list = ["ZoomIn", "Flash", "SwipeLR", "Spin", "WhipPanLR"]
    
    print("\n" + "="*60)
    print("FAST BATCH TRANSITION PROCESSING")
    print(f"Processing {len(transitions_list)} transitions at 720p")
    print("="*60)
    
    successful = []
    failed = []
    
    for i, transition in enumerate(transitions_list, 1):
        print(f"\n[{i}/{len(transitions_list)}] {transition}")
        
        output_file = os.path.join(output_folder, f"{transition.lower()}_fast.mp4")
        
        try:
            apply_transition_fast(
                video1_path, video2_path,
                output_file,
                transition_name=transition,
                duration=duration,
                process_res=(1280, 720)  # 720p for speed
            )
            successful.append(transition)
            print(f"[OK] {transition} completed!")
        except Exception as e:
            failed.append((transition, str(e)))
            print(f"[ERROR] {transition} failed: {e}")
    
    # Summary
    print("\n" + "="*60)
    print("BATCH PROCESSING COMPLETE")
    print(f"Successful: {len(successful)}/{len(transitions_list)}")
    if successful:
        print(f"Completed: {', '.join(successful)}")
    if failed:
        print(f"Failed: {[name for name, _ in failed]}")
    print(f"Output folder: {output_folder}")
    print("="*60)


def main():
    """Main function"""
    # Input videos
    video1 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge1.mp4"
    video2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge2.mp4"
    
    # Output folder
    output_folder = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\transition_outputs"
    
    print("\n" + "="*60)
    print("FAST TRANSITION RENDERER")
    print("Processing at 720p for speed")
    print("="*60)
    
    # Option 1: Single transition example
    print("\n1. Creating single transition example...")
    single_output = os.path.join(output_folder, "zoom_fast_complete.mp4")
    
    apply_transition_fast(
        video1, video2,
        single_output,
        transition_name="ZoomIn",
        duration=0.75,
        process_res=(1280, 720)  # 720p processing
    )
    
    # Option 2: Batch process multiple transitions
    print("\n2. Batch processing multiple transitions...")
    
    # Select transitions to process
    transitions_to_process = [
        "Flash",
        "SwipeLR", 
        "Spin",
        "WhipPanLR",
        "EdgeGlitch"
    ]
    
    batch_process_transitions(
        video1, video2,
        output_folder,
        transitions_list=transitions_to_process,
        duration=0.75
    )
    
    print("\n" + "="*60)
    print("ALL PROCESSING COMPLETE!")
    print(f"Check output folder: {output_folder}")
    print("All videos contain BOTH complete input videos with transitions")
    print("="*60)


if __name__ == "__main__":
    main()