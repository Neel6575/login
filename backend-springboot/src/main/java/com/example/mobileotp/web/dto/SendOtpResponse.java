package com.example.mobileotp.web.dto;

public class SendOtpResponse {
    private String message;
    private String otpForDemo;

    public SendOtpResponse(String message, String otpForDemo) {
        this.message = message;
        this.otpForDemo = otpForDemo;
    }

    public String getMessage() {
        return message;
    }

    public String getOtpForDemo() {
        return otpForDemo;
    }
}


