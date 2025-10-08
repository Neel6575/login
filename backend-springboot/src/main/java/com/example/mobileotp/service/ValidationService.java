package com.example.mobileotp.service;

import org.springframework.stereotype.Service;

import java.util.regex.Pattern;

@Service
public class ValidationService {
    private static final Pattern MOBILE_PATTERN = Pattern.compile("^[0-9]{10,15}$");
    private static final Pattern EMAIL_PATTERN = Pattern.compile("^[A-Za-z0-9+_.-]+@(.+)$");

    public boolean isMobile(String identifier) {
        return identifier != null && MOBILE_PATTERN.matcher(identifier).matches();
    }

    public boolean isEmail(String identifier) {
        return identifier != null && EMAIL_PATTERN.matcher(identifier).matches();
    }
}


