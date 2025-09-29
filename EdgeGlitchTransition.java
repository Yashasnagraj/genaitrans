package com.example;

import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.image.BufferedImage;
import java.awt.image.ConvolveOp;
import java.awt.image.Kernel;

import org.bytedeco.ffmpeg.global.avcodec;
import org.bytedeco.ffmpeg.global.avutil;
import org.bytedeco.javacv.FFmpegFrameGrabber;
import org.bytedeco.javacv.FFmpegFrameRecorder;
import org.bytedeco.javacv.FFmpegLogCallback;
import org.bytedeco.javacv.Frame;
import org.bytedeco.javacv.Java2DFrameConverter;

public class EdgeGlitchTransition {

    // --- CONFIGURATION ---
    private static final String INPUT_VIDEO_1 = "edge1.mp4";
    private static final String INPUT_VIDEO_2 = "edge2.mp4";
    private static final String OUTPUT_VIDEO = "output_smooth_white_edge.mp4";

    public static void main(String[] args) throws Exception {
        FFmpegLogCallback.set();

        // --- 1. INITIALIZE GRABBERS ---
        FFmpegFrameGrabber grabber1 = new FFmpegFrameGrabber(INPUT_VIDEO_1);
        FFmpegFrameGrabber grabber2 = new FFmpegFrameGrabber(INPUT_VIDEO_2);
        
        grabber1.start();
        int totalFramesInClip1 = grabber1.getLengthInFrames();
        double frameRate = grabber1.getFrameRate();
        int masterWidth = grabber1.getImageWidth();
        int masterHeight = grabber1.getImageHeight();
        grabber1.stop();
        grabber1.start();
        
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

        // --- 2. INITIALIZE RECORDER WITH MASTER SETTINGS ---
        FFmpegFrameRecorder recorder = new FFmpegFrameRecorder(
            OUTPUT_VIDEO,
            masterWidth,
            masterHeight,
            outputAudioChannels
        );
        
        recorder.setFrameRate(frameRate);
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

        // --- 3. PLAY FIRST CLIP ---
        long framesToPlayCleanly = totalFramesInClip1 - 1;

        System.out.println("Part 1: Playing initial clip up to the transition point...");
        for (int i = 0; i < framesToPlayCleanly; i++) {
            recorder.record(grabber1.grab());
        }

        // --- 4. PERFORM THE 7-FRAME QUICK TRANSITION ---
        System.out.println("Part 2: Performing 7-Frame Quick Transition...");

        // Step A: Grab and clone all necessary SOURCE frames first.
        System.out.println("-> Securing all source frames for the transition...");
        Frame lastFrameClip1 = grabber1.grab().clone();
        Frame clip2_frame1 = grabber2.grab().clone();
        Frame clip2_frame2 = grabber2.grab().clone();
        Frame clip2_frame3 = grabber2.grab().clone();
        Frame clip2_frame4 = grabber2.grab().clone();

        // Step B: Create and record each frame of the sequence one-by-one.
        System.out.println("-> Assembling and recording 7-frame sequence one-by-one...");

        // Frame 1: Edge effect on the last frame of clip 1.
        recorder.record(createEdgeEffectFrame(lastFrameClip1, converter, true, masterWidth, masterHeight));
        
        // Frame 2: Normal last frame of clip 1.
        recorder.record(lastFrameClip1);
        
        // Frame 3: Edge effect on the last frame of clip 1 (Repeat).
        recorder.record(createEdgeEffectFrame(lastFrameClip1, converter, true, masterWidth, masterHeight));
        
        // Frame 4: Edge effect on the first frame of clip 2.
        recorder.record(createEdgeEffectFrame(clip2_frame1, converter, true, masterWidth, masterHeight));
        
        // Frame 5: Normal second frame of clip 2.
        recorder.record(clip2_frame2);
        
        // Frame 6: Edge effect on the third frame of clip 2.
        recorder.record(createEdgeEffectFrame(clip2_frame3, converter, true, masterWidth, masterHeight));
        
        // Frame 7: Normal fourth frame of clip 2.
        recorder.record(clip2_frame4);


        // --- 5. PLAY THE REST OF THE SECOND CLIP ---
        System.out.println("Part 3: Playing final clip...");
        Frame remainingFrame;
        // The grabber is now at the 5th frame of clip 2, so this loop continues correctly.
        while ((remainingFrame = grabber2.grab()) != null) {
            recorder.record(remainingFrame);
        }

        // --- 6. FINALIZE AND CLEAN UP ---
        System.out.println("Finalizing video...");
        recorder.close();
        grabber1.close();
        grabber2.close();
        System.out.println("Done! Video saved to " + OUTPUT_VIDEO);
    }
    
    /**
     * Creates a new Frame with a SMOOTH, PURE WHITE, VISIBLE edge detection filter applied.
     */
    private static Frame createEdgeEffectFrame(Frame sourceFrame, Java2DFrameConverter converter, boolean muteAudio, int targetWidth, int targetHeight) {
        if (sourceFrame == null || sourceFrame.image == null) return null;

        BufferedImage sourceImage = converter.convert(sourceFrame);
        if (sourceImage == null) return null;

        BufferedImage processedImage = new BufferedImage(targetWidth, targetHeight, BufferedImage.TYPE_INT_ARGB);
        Graphics2D g = processedImage.createGraphics();
        g.setRenderingHint(RenderingHints.KEY_INTERPOLATION, RenderingHints.VALUE_INTERPOLATION_BILINEAR);
        g.drawImage(sourceImage, 0, 0, targetWidth, targetHeight, null);
        g.dispose();

        float[] blurKernel = { 1/16f, 2/16f, 1/16f, 2/16f, 4/16f, 2/16f, 1/16f, 2/16f, 1/16f };
        ConvolveOp blurOp = new ConvolveOp(new Kernel(3, 3, blurKernel));
        BufferedImage blurredImage = new BufferedImage(targetWidth, targetHeight, BufferedImage.TYPE_INT_ARGB);
        blurOp.filter(processedImage, blurredImage);
        
        float[] edgeKernel = { 0.0f, -1.0f, 0.0f, -1.0f, 4.0f, -1.0f, 0.0f, -1.0f, 0.0f };
        ConvolveOp edgeOp = new ConvolveOp(new Kernel(3, 3, edgeKernel));
        BufferedImage edgeImage = new BufferedImage(targetWidth, targetHeight, BufferedImage.TYPE_INT_ARGB);
        edgeOp.filter(blurredImage, edgeImage);
        
        for (int y = 0; y < edgeImage.getHeight(); y++) {
            for (int x = 0; x < edgeImage.getWidth(); x++) {
                int pixel = edgeImage.getRGB(x, y);
                if ((pixel & 0x00FFFFFF) > 0x000A0A0A) { 
                    edgeImage.setRGB(x, y, 0xFFFFFFFF); 
                } else {
                    edgeImage.setRGB(x, y, 0x00000000); 
                }
            }
        }

        Frame outputFrame = converter.convert(edgeImage);
        if (!muteAudio && sourceFrame.samples != null) {
            outputFrame.samples = sourceFrame.samples;
        }
        
        return outputFrame;
    }
}
