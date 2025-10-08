package com.example.mobileotp.service;

import com.example.mobileotp.domain.OTP;
import com.example.mobileotp.repository.OTPRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.security.SecureRandom;
import java.time.OffsetDateTime;

@Service
public class OtpService {
    private final OTPRepository otpRepository;
    private final SecureRandom secureRandom = new SecureRandom();

    public OtpService(OTPRepository otpRepository) {
        this.otpRepository = otpRepository;
    }

    public String generateOtp() {
        int code = 100000 + secureRandom.nextInt(900000);
        return String.valueOf(code);
    }

    @Transactional
    public OTP saveOtp(String identifier, String otp, OffsetDateTime expiresAt) {
        otpRepository.deleteByMobile(identifier);
        OTP entity = new OTP();
        entity.setMobile(identifier);
        entity.setOtp(otp);
        entity.setExpiresAt(expiresAt);
        entity.setUsed(false);
        return otpRepository.save(entity);
    }
}


