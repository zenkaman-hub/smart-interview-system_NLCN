package com.interviewsystem.backend.answer.controller;

import com.interviewsystem.backend.aiintegration.FastApiClient;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import org.springframework.http.CacheControl;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.concurrent.TimeUnit;

@RestController
@RequestMapping("/api/v1/speech")
public class SpeechController {

    private final FastApiClient fastApiClient;

    public SpeechController(FastApiClient fastApiClient) {
        this.fastApiClient = fastApiClient;
    }

    public record TtsRequest(
            @NotBlank @Size(max = 1500) String text,
            @Size(max = 64) String voice,
            @Size(max = 16) String rate
    ) {
    }

    @PostMapping(value = "/tts", produces = "audio/mpeg")
    public ResponseEntity<byte[]> synthesize(@Valid @RequestBody TtsRequest request) {
        byte[] mp3Bytes = fastApiClient.synthesizeSpeech(request.text(), request.voice(), request.rate());
        return ResponseEntity.ok()
                .contentType(MediaType.valueOf("audio/mpeg"))
                .cacheControl(CacheControl.maxAge(1, TimeUnit.HOURS).cachePrivate())
                .body(mp3Bytes);
    }
}
