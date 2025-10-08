package com.example.mobileotp.repository;

import com.example.mobileotp.domain.OTP;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
public interface OTPRepository extends JpaRepository<OTP, Long> {
    void deleteByMobile(String mobile);
    Optional<OTP> findFirstByMobileAndOtpAndUsedIsFalse(String mobile, String otp);
}


