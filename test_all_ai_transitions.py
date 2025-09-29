"""
Test All AI Transitions with Available Videos
This script tests all implemented transitions including the new Gen AI ones
"""

import os
import sys
import time
from video_editor import apply_single_transition, stitch_videos

# Define input videos
VIDEO_1 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\edge2.mp4"
VIDEO_2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\test_transitions\zoom_test.mp4"

# Alternative videos for testing
ALT_VIDEO_1 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\test_transitions\flash_test.mp4"
ALT_VIDEO_2 = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\test_transitions\spin_test.mp4"

# Output directory
OUTPUT_DIR = r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\gen_ai_output"

# All transitions to test (grouped by category)
ALL_TRANSITIONS = {
    "Original Transitions": {
        "WhipPan": ["WhipPanLR", "WhipPanRL", "WhipPanTB", "WhipPanBT"],
        "Flash": ["Flash", "FlashExposure", "StrobeFlash", "ColoredFlash"],
        "Swipe": ["SwipeLR", "SwipeRL", "SwipeTB", "SwipeBT", "DiagonalSwipe", "CurtainSwipe", "IrisSwipe"],
        "Zoom": ["ZoomIn", "ZoomOut", "ZoomRotate", "DollyZoom", "CrashZoom", "LensZoom"],
        "EdgeGlitch": ["EdgeGlitch", "Datamosh", "ScanLines", "DigitalCorruption"],
        "Spin": ["Spin", "BarrelRoll", "MultiAxisSpin", "SpiralSpin", "TurbulentSpin"],
        "Blur": ["DirectionalBlur", "RadialBlur", "BoxBlur", "GaussianBlur", "TiltShiftBlur", "LensBlur", "SpiralBlur"]
    },
    "AI Depth Transitions": {
        "Depth": ["DepthPeel", "DepthWarp", "DepthParallax"]
    },
    "AI Seamless Transitions": {
        "AIBlend": ["AISeamlessBlend", "AIMorph", "AIStyleTransfer"]
    },
    "AI Enhanced Transitions": {
        "AIZoom": ["AIZoomSuperRes", "AIZoomDepthAware"],
        "AIBlur": ["AIBlurDepth", "AIBlurMotion"]
    }
}


def check_video_exists(video_path):
    """Check if video file exists"""
    if os.path.exists(video_path):
        size_mb = os.path.getsize(video_path) / (1024 * 1024)
        print(f"[OK] Found: {os.path.basename(video_path)} ({size_mb:.2f} MB)")
        return True
    else:
        print(f"[X] Not found: {video_path}")
        return False


def test_single_transition(video1, video2, transition_name, duration=1.0):
    """Test a single transition and save output"""
    output_file = os.path.join(OUTPUT_DIR, f"{transition_name.lower()}_output.mp4")

    try:
        print(f"  Testing {transition_name}...", end=" ")
        start_time = time.time()

        apply_single_transition(
            video1, video2,
            output_file,
            transition=transition_name,
            duration=duration
        )

        elapsed = time.time() - start_time

        if os.path.exists(output_file):
            size_mb = os.path.getsize(output_file) / (1024 * 1024)
            print(f"[OK] Success ({elapsed:.1f}s, {size_mb:.2f} MB)")
            return True
        else:
            print(f"[FAIL] Failed (no output file)")
            return False

    except Exception as e:
        print(f"[ERROR] Error: {str(e)[:50]}")
        return False


def test_category(category_name, transitions_dict, video1, video2):
    """Test all transitions in a category"""
    print(f"\n{'='*60}")
    print(f"{category_name.upper()}")
    print(f"{'='*60}")

    total = 0
    successful = 0

    for group_name, transition_list in transitions_dict.items():
        print(f"\n{group_name}:")
        for transition in transition_list:
            total += 1
            # Use longer duration for AI transitions
            duration = 1.5 if "AI" in transition else 1.0
            if test_single_transition(video1, video2, transition, duration):
                successful += 1

    print(f"\nCategory Summary: {successful}/{total} successful")
    return successful, total


def create_combined_demo():
    """Create a demo video with multiple transitions"""
    print(f"\n{'='*60}")
    print("CREATING COMBINED DEMO")
    print(f"{'='*60}")

    # Select a few showcase transitions
    showcase_transitions = [
        "WhipPanLR", "Flash", "ZoomIn", "EdgeGlitch", "Spin",
        "DepthPeel", "AISeamlessBlend", "AIZoomSuperRes", "AIBlurDepth"
    ]

    # We need more videos for a sequence
    videos = []
    available_videos = [
        VIDEO_1, VIDEO_2, ALT_VIDEO_1, ALT_VIDEO_2,
        r"C:\Users\yashr\OneDrive\Desktop\SAM_PYTRANS\test_transitions\whippan_test.mp4"
    ]

    # Use available videos
    for v in available_videos:
        if os.path.exists(v):
            videos.append(v)
            if len(videos) >= len(showcase_transitions) + 1:
                break

    if len(videos) < 2:
        print("Not enough videos for combined demo")
        return

    # Adjust transitions to match video count
    transitions_to_use = showcase_transitions[:len(videos)-1]

    output_file = os.path.join(OUTPUT_DIR, "combined_showcase.mp4")

    try:
        print(f"Creating showcase with {len(videos)} videos and {len(transitions_to_use)} transitions")
        print(f"Transitions: {', '.join(transitions_to_use)}")

        stitch_videos(
            videos,
            transitions_to_use,
            output_file,
            trans_duration=1.2,
            codec="libx264",
            crf=18
        )

        if os.path.exists(output_file):
            size_mb = os.path.getsize(output_file) / (1024 * 1024)
            print(f"[OK] Combined showcase created ({size_mb:.2f} MB)")
        else:
            print("[FAIL] Failed to create combined showcase")

    except Exception as e:
        print(f"[ERROR] Error creating showcase: {e}")


def main():
    """Main test function"""
    print("\n" + "="*70)
    print("TESTING ALL AI VIDEO TRANSITIONS")
    print("="*70)

    # Check input videos
    print("\nChecking input videos:")
    video1_exists = check_video_exists(VIDEO_1)
    video2_exists = check_video_exists(VIDEO_2)

    # Select videos to use
    if video1_exists and video2_exists:
        v1, v2 = VIDEO_1, VIDEO_2
    elif video1_exists and check_video_exists(ALT_VIDEO_2):
        v1, v2 = VIDEO_1, ALT_VIDEO_2
        print(f"Using alternative video 2: {ALT_VIDEO_2}")
    elif check_video_exists(ALT_VIDEO_1) and check_video_exists(ALT_VIDEO_2):
        v1, v2 = ALT_VIDEO_1, ALT_VIDEO_2
        print(f"Using alternative videos")
    else:
        print("\n[ERROR] Error: Need at least 2 video files to test transitions")
        print("Please ensure video files exist in the specified paths")
        return

    # Check output directory
    print(f"\nOutput directory: {OUTPUT_DIR}")
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print("Created output directory")

    # Test all transition categories
    total_transitions = 0
    successful_transitions = 0

    # Test original transitions
    success, total = test_category("Original Transitions",
                                   ALL_TRANSITIONS["Original Transitions"], v1, v2)
    successful_transitions += success
    total_transitions += total

    # Test AI transitions (may fail if dependencies not installed)
    print("\n" + "="*70)
    print("TESTING AI-POWERED TRANSITIONS")
    print("Note: Some may fail if AI dependencies are not installed")
    print("="*70)

    for category in ["AI Depth Transitions", "AI Seamless Transitions", "AI Enhanced Transitions"]:
        success, total = test_category(category,
                                       ALL_TRANSITIONS[category], v1, v2)
        successful_transitions += success
        total_transitions += total

    # Create combined demo
    create_combined_demo()

    # Final summary
    print("\n" + "="*70)
    print("FINAL SUMMARY")
    print("="*70)
    print(f"Total transitions tested: {total_transitions}")
    print(f"Successful: {successful_transitions}")
    print(f"Failed: {total_transitions - successful_transitions}")
    success_rate = (successful_transitions / total_transitions * 100) if total_transitions > 0 else 0
    print(f"Success rate: {success_rate:.1f}%")

    print(f"\nOutput files saved in: {OUTPUT_DIR}")

    # List created files
    print("\nCreated files:")
    try:
        files = os.listdir(OUTPUT_DIR)
        mp4_files = [f for f in files if f.endswith('.mp4')]
        for f in sorted(mp4_files):
            file_path = os.path.join(OUTPUT_DIR, f)
            size_mb = os.path.getsize(file_path) / (1024 * 1024)
            print(f"  - {f} ({size_mb:.2f} MB)")
    except Exception as e:
        print(f"Error listing files: {e}")


if __name__ == "__main__":
    # Add parent directory to path for imports
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    try:
        main()
    except KeyboardInterrupt:
        print("\n\nTest interrupted by user")
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()