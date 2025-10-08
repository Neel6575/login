package com.example.mobileotp.web;

import com.example.mobileotp.domain.OTP;
import com.example.mobileotp.domain.User;
import com.example.mobileotp.repository.OTPRepository;
import com.example.mobileotp.repository.UserRepository;
import com.example.mobileotp.service.*;
import com.example.mobileotp.web.dto.*;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.time.OffsetDateTime;
import java.time.ZoneOffset;
import java.util.Optional;

@RestController
@RequestMapping
public class AuthController {
    private final ValidationService validationService;
    private final OtpService otpService;
    private final MailService mailService;
    private final HashService hashService;
    private final JwtService jwtService;
    private final OTPRepository otpRepository;
    private final UserRepository userRepository;

    public AuthController(ValidationService validationService,
                          OtpService otpService,
                          MailService mailService,
                          HashService hashService,
                          JwtService jwtService,
                          OTPRepository otpRepository,
                          UserRepository userRepository) {
        this.validationService = validationService;
        this.otpService = otpService;
        this.mailService = mailService;
        this.hashService = hashService;
        this.jwtService = jwtService;
        this.otpRepository = otpRepository;
        this.userRepository = userRepository;
    }

    @PostMapping("/send-otp")
    public ResponseEntity<SendOtpResponse> sendOtp(@Valid @RequestBody SendOtpRequest request) {
        String identifier = request.getIdentifier().trim();

        boolean isMobile = validationService.isMobile(identifier);
        boolean isEmail = validationService.isEmail(identifier);
        if (!isMobile && !isEmail) {
            return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                    .body(new SendOtpResponse("Invalid input. Must be a valid 10-15 digit mobile number (e.g., 8171568296) or a valid email address.", "Hidden"));
        }

        String otp = otpService.generateOtp();
        OffsetDateTime expiresAt = OffsetDateTime.now(ZoneOffset.UTC).plusMinutes(5);
        otpService.saveOtp(identifier, otp, expiresAt);

        String demoMessage = "OTP processing complete";
        String otpForDemo = "Hidden";

        if (isMobile) {
            System.out.println("[DEMO] Sent OTP to mobile " + identifier + ": " + otp);
            demoMessage = "OTP sent! (Demo OTP in terminal)";
            otpForDemo = otp;
        } else {
            boolean sent = mailService.sendOtpEmail(identifier, otp);
            if (!sent) {
                return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
                        .body(new SendOtpResponse("Email sending failed. Please check backend SMTP configuration (App Password).", "Hidden"));
            }
            demoMessage = "OTP sent! Check your email inbox.";
            otpForDemo = "Email Sent";
        }

        return ResponseEntity.ok(new SendOtpResponse(demoMessage, otpForDemo));
    }

    @PostMapping("/verify-otp")
    @Transactional
    public ResponseEntity<?> verifyOtp(@Valid @RequestBody VerifyOtpRequest request) {
        String identifier = request.getIdentifier().trim();
        String otp = request.getOtp().trim();

        Optional<OTP> match = otpRepository.findFirstByMobileAndOtpAndUsedIsFalse(identifier, otp);
        if (match.isEmpty()) {
            return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                    .body(new ErrorResponse("Invalid OTP or OTP already used"));
        }

        OTP dbOtp = match.get();
        if (OffsetDateTime.now(ZoneOffset.UTC).isAfter(dbOtp.getExpiresAt())) {
            dbOtp.setUsed(true);
            otpRepository.save(dbOtp);
            return ResponseEntity.status(HttpStatus.BAD_REQUEST)
                    .body(new ErrorResponse("OTP expired"));
        }

        dbOtp.setUsed(true);
        otpRepository.save(dbOtp);

        String hashedIdentifier = hashService.sha256(identifier);
        User user = userRepository.findByIdentifier(hashedIdentifier)
                .map(u -> { u.setVerified(true); return u; })
                .orElseGet(() -> {
                    User u = new User();
                    u.setIdentifier(hashedIdentifier);
                    u.setVerified(true);
                    return u;
                });
        user = userRepository.save(user);

        String token = jwtService.generateToken(identifier, user.getId());

        return ResponseEntity.ok(new VerifyOtpResponse("OTP verified successfully", token, identifier));
    }

    static class ErrorResponse {
        public final String detail;
        ErrorResponse(String detail) { this.detail = detail; }
        public String getDetail() { return detail; }
    }
}


