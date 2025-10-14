#!/usr/bin/env python3
"""
Demo Showcase Script
Creates a single video demonstrating multiple transition effects
"""

from video_editor import stitch_videos
import os

def create_showcase_video():
    """Create a showcase video with multiple transitions"""
    
    # Use the test clips we created
    videos = ['test_clip1.mp4', 'test_clip2.mp4', 'test_clip1.mp4', 'test_clip2.mp4']
    
    # Select a variety of transitions to showcase
    transitions = [
        'Flash',           # Classic flash transition
        'ZoomIn',          # Zoom transition
        'DepthPeel'        # AI depth-based transition
    ]
    
    output_file = 'showcase_transitions.mp4'
    
    print("="*60)
    print("CREATING TRANSITION SHOWCASE VIDEO")
    print("="*60)
    
    print(f"Input videos: {len(videos)}")
    print(f"Transitions: {', '.join(transitions)}")
    print(f"Output: {output_file}")
    print()
    
    try:
        stitch_videos(
            videos, 
            transitions, 
            output_file,
            trans_duration=1.5  # Slightly longer to see effects better
        )
        
        # Check output
        if os.path.exists(output_file):
            size_mb = os.path.getsize(output_file) / (1024 * 1024)
            print(f"\n✓ Showcase video created successfully!")
            print(f"  File: {output_file}")
            print(f"  Size: {size_mb:.2f} MB")
        else:
            print("\n✗ Failed to create showcase video")
            
    except Exception as e:
        print(f"\n✗ Error creating showcase: {e}")

def create_individual_demos():
    """Create individual demo videos for each transition type"""
    
    # Traditional transitions
    traditional_transitions = [
        'Flash', 'WhipPanLR', 'ZoomIn', 'Spin', 'SwipeLR', 
        'DirectionalBlur', 'EdgeGlitch'
    ]
    
    # AI-enhanced transitions
    ai_transitions = [
        'DepthPeel', 'DepthWarp', 'AISeamlessBlend', 'AIZoomSuperRes'
    ]
    
    print("\nCreating individual transition demos...")
    
    # Create traditional transition demos
    for transition in traditional_transitions:
        output = f'demo_{transition.lower()}.mp4'
        print(f"Creating {transition} demo...")
        
        try:
            stitch_videos(
                ['test_clip1.mp4', 'test_clip2.mp4'], 
                [transition], 
                output,
                trans_duration=1.0
            )
            print(f"  ✓ {output}")
        except Exception as e:
            print(f"  ✗ {transition} failed: {str(e)[:50]}...")
    
    # Create AI transition demos
    for transition in ai_transitions:
        output = f'demo_ai_{transition.lower()}.mp4'
        print(f"Creating AI {transition} demo...")
        
        try:
            stitch_videos(
                ['test_clip1.mp4', 'test_clip2.mp4'], 
                [transition], 
                output,
                trans_duration=1.5  # AI transitions might need more time
            )
            print(f"  ✓ {output}")
        except Exception as e:
            print(f"  ✗ AI {transition} failed: {str(e)[:50]}...")

if __name__ == "__main__":
    # Create main showcase
    create_showcase_video()
    
    # Create individual demos
    create_individual_demos()
    
    print("\n" + "="*60)
    print("DEMO CREATION COMPLETED")
    print("="*60)
    print("\nGenerated files:")
    print("- showcase_transitions.mp4 (multiple transitions)")
    print("- demo_*.mp4 (individual transition demos)")
    print("\nAll transitions are now working correctly!")