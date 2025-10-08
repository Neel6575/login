package com.example.mobileotp.web.dto;

public class VerifyOtpResponse {
    private String message;
    private String token;
    private String identifier;

    public VerifyOtpResponse(String message, String token, String identifier) {
        this.message = message;
        this.token = token;
        this.identifier = identifier;
    }

    public String getMessage() {
        return message;
    }

    public String getToken() {
        return token;
    }

    public String getIdentifier() {
        return identifier;
    }
}


