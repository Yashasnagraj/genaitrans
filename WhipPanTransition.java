package com.example;

import java.awt.Graphics2D;
import java.awt.image.BufferedImage;

import org.bytedeco.ffmpeg.global.avcodec;
import org.bytedeco.ffmpeg.global.avutil;
import org.bytedeco.javacv.FFmpegFrameGrabber;
import org.bytedeco.javacv.FFmpegFrameRecorder;
import org.bytedeco.javacv.FFmpegLogCallback;
import org.bytedeco.javacv.Frame;
import org.bytedeco.javacv.Java2DFrameConverter;

import com.jhlabs.image.MotionBlurFilter;

public class WhipPanTransition {

    // --- CONFIGURATION ---
    private static final String INPUT_VIDEO_1 = "video3.mp4";
    private static final String INPUT_VIDEO_2 = "video2.mp4";
    private static final String OUTPUT_VIDEO = "output_whip_pan_final.mp4";

    // REMOVED: This constant is no longer needed.
    // private static final int PLAY_DURATION_BEFORE = 2;
    
    private static final double TRANSITION_DURATION = 0.75;
    private static final float MAX_BLUR_RADIUS = 200.0f;
    private static final float BLUR_ANGLE = 0.0f; // Horizontal

    public static void main(String[] args) throws Exception {
        FFmpegLogCallback.set();

        FFmpegFrameGrabber grabber1 = new FFmpegFrameGrabber(INPUT_VIDEO_1);
        FFmpegFrameGrabber grabber2 = new FFmpegFrameGrabber(INPUT_VIDEO_2);

        // --- NEW: Get video length and reset the grabber ---
        grabber1.start();
        int totalFramesInClip1 = grabber1.getLengthInFrames();
        // Reset the grabber by stopping and starting it again.
        grabber1.stop();
        grabber1.start();
        // --- END OF NEW LOGIC ---
        
        grabber2.start();

        int outputAudioChannels;
        int outputSampleRate;
        if (grabber1.getAudioChannels() > 0) {
            outputAudioChannels = grabber1.getAudioChannels();
            outputSampleRate = grabber1.getSampleRate();
        } else if (grabber2.getAudioChannels() > 0) {
            outputAudioChannels = grabber2.getAudioChannels();
            outputSampleRate = grabber2.getSampleRate();
        } else {
            outputAudioChannels = 0;
            outputSampleRate = 0;
        }

        FFmpegFrameRecorder recorder = new FFmpegFrameRecorder(
            OUTPUT_VIDEO,
            grabber1.getImageWidth(),
            grabber1.getImageHeight(),
            outputAudioChannels
        );
        recorder.setFrameRate(grabber1.getFrameRate());
        recorder.setVideoCodec(avcodec.AV_CODEC_ID_H264);
        recorder.setPixelFormat(avutil.AV_PIX_FMT_YUV420P);
        recorder.setVideoOption("crf", "18");
        recorder.setVideoOption("preset", "fast");
        
        if (outputAudioChannels > 0) {
            recorder.setAudioCodec(avcodec.AV_CODEC_ID_AAC);
            recorder.setSampleRate(outputSampleRate);
        }
        
        recorder.start();

        Java2DFrameConverter converter = new Java2DFrameConverter();

        // --- Core Logic ---
        double frameRate = grabber1.getFrameRate();
        int totalTransitionFrames = (int) (TRANSITION_DURATION * frameRate);
        if (totalTransitionFrames % 2 != 0) {
            totalTransitionFrames++;
        }
        int halfTransitionFrames = totalTransitionFrames / 2;

        // NEW: Calculate frames to play cleanly based on the actual length of Video 1.
        long framesToPlayCleanly = totalFramesInClip1 - halfTransitionFrames;

        if (framesToPlayCleanly < 0) {
            // NEW: Improved error message.
            System.err.println("Error: Video 1 is shorter than the transition duration!");
            recorder.close(); grabber1.close(); grabber2.close();
            return;
        }

        // 1. Play the "clean" part of Video 1
        System.out.println("Part 1: Playing initial clip up to the transition point...");
        for (int i = 0; i < framesToPlayCleanly; i++) {
            recorder.record(grabber1.grab());
        }

        // 2. Perform the two-part Whip Pan Transition
        System.out.println("Part 2: Performing whip pan transition...");
        Frame lastGoodFrame = null;

        // Part 2a: Whip OUT from Video 1 (Accelerates)
        for (int i = 0; i < halfTransitionFrames; i++) {
            Frame sourceFrame = grabber1.grab();
            if (sourceFrame == null || sourceFrame.image == null) sourceFrame = lastGoodFrame;
            if (sourceFrame == null) continue;
            
            double localProgress = (double) i / (halfTransitionFrames - 1);
            double easedProgress = easeInCubic(localProgress);
            
            double globalProgress = (double) i / (totalTransitionFrames - 1);
            
            processTransitionFrame(sourceFrame, globalProgress, easedProgress, true, converter, recorder);
            
            if(sourceFrame.image != null) lastGoodFrame = sourceFrame.clone();
        }

        // Part 2b: Whip IN to Video 2 (Decelerates)
        lastGoodFrame = null;
        for (int i = 0; i < halfTransitionFrames; i++) {
            Frame sourceFrame = grabber2.grab();
            if (sourceFrame == null || sourceFrame.image == null) sourceFrame = lastGoodFrame;
            if (sourceFrame == null) continue;
            
            double localProgress = (double) i / (halfTransitionFrames - 1);
            double easedProgress = easeOutCubic(localProgress);
            
            double globalProgress = (double) (i + halfTransitionFrames) / (totalTransitionFrames - 1);
            
            processTransitionFrame(sourceFrame, globalProgress, easedProgress, false, converter, recorder);
            
            if(sourceFrame.image != null) lastGoodFrame = sourceFrame.clone();
        }

        // 3. Play the rest of Video 2
        System.out.println("Part 3: Playing final clip...");
        while ((lastGoodFrame = grabber2.grab()) != null) {
            recorder.record(lastGoodFrame);
        }

        System.out.println("Finalizing video...");
        recorder.close();
        grabber1.close();
        grabber2.close();
        System.out.println("Done! Video saved to " + OUTPUT_VIDEO);
    }
    
    // ... (The rest of the methods are unchanged and correct) ...
    private static double easeInCubic(double t) { return t * t * t; }
    private static double easeOutCubic(double t) { return 1 - Math.pow(1 - t, 3); }
    
    private static void processTransitionFrame(Frame sourceFrame, double globalProgress, double easedLocalProgress, boolean isWhipOut, Java2DFrameConverter converter, FFmpegFrameRecorder recorder) throws Exception {
        if (sourceFrame.image == null) {
            if (sourceFrame.samples != null && recorder.getAudioChannels() > 0) recorder.recordSamples(sourceFrame.samples);
            return;
        }
        
        BufferedImage sourceImage = converter.convert(sourceFrame);
        if (sourceImage == null) return;

        int width = sourceImage.getWidth();
        int height = sourceImage.getHeight();
        
        int offsetX;
        if (isWhipOut) {
            offsetX = (int) (-easedLocalProgress * width);
        } else {
            offsetX = (int) ((1.0 - easedLocalProgress) * width);
        }

        BufferedImage finalImage = new BufferedImage(width, height, sourceImage.getType());
        Graphics2D g2d = finalImage.createGraphics();
        
        g2d.drawImage(sourceImage, offsetX, 0, null);
        g2d.drawImage(sourceImage, offsetX - width, 0, null); 
        g2d.drawImage(sourceImage, offsetX + width, 0, null);
        g2d.dispose();

        double effectProgress = Math.sin(globalProgress * Math.PI);
        float blurRadius = (float) (effectProgress * MAX_BLUR_RADIUS);

        if (blurRadius > 1.0) {
            MotionBlurFilter blurFilter = new MotionBlurFilter();
            blurFilter.setAngle((float) Math.toRadians(BLUR_ANGLE)); 
            blurFilter.setDistance(blurRadius);
            finalImage = blurFilter.filter(finalImage, null);
        }
       
        Frame outputFrame = converter.convert(finalImage);
        if (sourceFrame.samples != null) {
            outputFrame.samples = sourceFrame.samples;
        }
        recorder.record(outputFrame);
    }
}