"""
Demo Script: Apply All Transitions
Applies all available transitions to two input videos and saves them separately
"""

import os
import sys
from video_editor import stitch_videos, apply_single_transition, TRANSITION_EFFECTS
from datetime import datetime


def create_all_transitions_demo(video1_path, video2_path, output_folder, duration=0.75):
    """
    Apply all available transitions between two videos and save each separately
    
    Args:
        video1_path: Path to first video
        video2_path: Path to second video
        output_folder: Folder to save all transition outputs
        duration: Duration of each transition in seconds
    """
    # Create output folder if it doesn't exist
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)
        print(f"Created output folder: {output_folder}")
    
    # Check if input videos exist
    if not os.path.exists(video1_path):
        print(f"Error: Video file not found: {video1_path}")
        return
    if not os.path.exists(video2_path):
        print(f"Error: Video file not found: {video2_path}")
        return
    
    # Get list of all transitions
    transitions = list(TRANSITION_EFFECTS.keys())
    
    print(f"\n{'='*60}")
    print(f"Applying {len(transitions)} transitions")
    print(f"Input videos: {os.path.basename(video1_path)}, {os.path.basename(video2_path)}")
    print(f"Output folder: {output_folder}")
    print(f"Transition duration: {duration} seconds")
    print(f"{'='*60}\n")
    
    # Track successful and failed transitions
    successful = []
    failed = []
    
    # Apply each transition
    for i, transition_name in enumerate(transitions, 1):
        output_file = os.path.join(output_folder, f"{transition_name.lower()}_transition.mp4")
        
        print(f"\n[{i}/{len(transitions)}] Processing: {transition_name}")
        print(f"  Output: {output_file}")
        
        try:
            # Apply the transition
            apply_single_transition(
                video1_path,
                video2_path,
                output_file,
                transition=transition_name,
                duration=duration
            )
            successful.append(transition_name)
            print(f"  [SUCCESS] {transition_name}")
            
        except Exception as e:
            failed.append((transition_name, str(e)))
            print(f"  [FAILED] {transition_name}")
            print(f"    Error: {e}")
    
    # Print summary
    print(f"\n{'='*60}")
    print(f"SUMMARY")
    print(f"{'='*60}")
    print(f"Total transitions: {len(transitions)}")
    print(f"Successful: {len(successful)}")
    print(f"Failed: {len(failed)}")
    
    if successful:
        print(f"\nSuccessful transitions ({len(successful)}):")
        for name in successful:
            print(f"  [OK] {name}")
    
    if failed:
        print(f"\nFailed transitions ({len(failed)}):")
        for name, error in failed:
            print(f"  [ERROR] {name}: {error}")
    
    print(f"\nAll output files saved to: {output_folder}")
    
    # Create a summary file
    summary_file = os.path.join(output_folder, "transition_summary.txt")
    with open(summary_file, 'w') as f:
        f.write(f"Transition Demo Summary\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"{'='*60}\n\n")
        f.write(f"Input Videos:\n")
        f.write(f"  1. {video1_path}\n")
        f.write(f"  2. {video2_path}\n\n")
        f.write(f"Transition Duration: {duration} seconds\n\n")
        f.write(f"Results:\n")
        f.write(f"  Total: {len(transitions)}\n")
        f.write(f"  Successful: {len(successful)}\n")
        f.write(f"  Failed: {len(failed)}\n\n")
        
        if successful:
            f.write(f"Successful Transitions:\n")
            for name in successful:
                f.write(f"  [OK] {name} -> {name.lower()}_transition.mp4\n")
        
        if failed:
            f.write(f"\nFailed Transitions:\n")
            for name, error in failed:
                f.write(f"  [ERROR] {name}: {error}\n")
    
    print(f"\nSummary saved to: {summary_file}")


def create_showcase_video(video1_path, video2_path, output_file, duration=0.5):
    """
    Create a single showcase video with all transitions in sequence
    
    Args:
        video1_path: Path to first video
        video2_path: Path to second video
        output_file: Output showcase video file
        duration: Duration of each transition
    """
    print("\nCreating showcase video with all transitions...")
    
    # Create a sequence of videos alternating between video1 and video2
    # with different transitions
    transitions = list(TRANSITION_EFFECTS.keys())[:7]  # Use first 7 main transitions
    
    # Create video sequence
    video_sequence = []
    transition_sequence = []
    
    for i, trans in enumerate(transitions):
        if i % 2 == 0:
            video_sequence.extend([video1_path, video2_path])
        else:
            video_sequence.extend([video2_path, video1_path])
        transition_sequence.append(trans)
    
    # Add last video
    video_sequence.append(video1_path if len(transitions) % 2 == 0 else video2_path)
    
    try:
        stitch_videos(
            video_sequence[:len(transition_sequence)+1],
            transition_sequence,
            output_file,
            trans_duration=duration
        )
        print(f"✓ Showcase video saved to: {output_file}")
    except Exception as e:
        print(f"✗ Failed to create showcase video: {e}")


def main():
    """Main function to run the demo"""
    # Input videos
    video1 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge1.mp4"
    video2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge2.mp4"
    
    # Output folder for individual transitions
    output_folder = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\transition_outputs"
    
    # Transition duration
    transition_duration = 0.75  # seconds
    
    # Apply all transitions individually
    create_all_transitions_demo(video1, video2, output_folder, transition_duration)
    
    # Optionally create a showcase video with multiple transitions
    showcase_file = os.path.join(output_folder, "showcase_all_transitions.mp4")
    # Uncomment the line below to create a showcase video
    # create_showcase_video(video1, video2, showcase_file, duration=0.5)


if __name__ == "__main__":
    main()