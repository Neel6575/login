import React, { useState, useRef, useEffect } from "react";
import axios from "axios";
import "./App.css";
import BrainLogo from "./brain_logo.png";

const API_BASE = "http://localhost:8001";
const OTP_LENGTH = 6;

function App() {
  const [identifier, setIdentifier] = useState("");
  const [mode, setMode] = useState("mobile");
  const [otp, setOtp] = useState("");
  const [stage, setStage] = useState("input"); // 'input' or 'otp'
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const otpInputRefs = useRef([]);
  const inputRef = useRef(null);

  useEffect(() => {
    if (stage === "otp" && otpInputRefs.current[0]) {
      otpInputRefs.current[0].focus();
    }
    if (stage === "input" && inputRef.current) {
      inputRef.current.focus();
    }
  }, [stage, mode]);

  // Function to handle redirection on successful verification
  const handleSuccessRedirect = (token, identifier) => {
    // Save the token/identifier in local storage for the next page to use
    localStorage.setItem("auth_token", token);
    localStorage.setItem("user_identifier", identifier);

    // 🎯 REDIRECT PATH: Assumes CustomerDashboard is a sibling folder to mobile-otp-project
    window.location.href = "../CustomerDashboard/Calculative_Customer.html";
  };

  const sendOTP = async () => {
    setError("");
    setMessage("");
    try {
      const response = await axios.post(`${API_BASE}/send-otp`, { identifier });

      const demo_value = response.data.otp_for_demo;

      if (mode === "mobile") {
        setMessage(
          `OTP sent! Demo OTP: ${demo_value} (Check backend terminal)`
        );
      } else {
        setMessage(`OTP sent! Check your inbox.`);
      }

      setStage("otp");
      setOtp("");
    } catch (err) {
      const detail =
        err.response?.data?.detail || "Network Error or Backend Down";
      setError(`Error sending OTP: ${detail}`);
    }
  };

  const verifyOTP = async () => {
    setError("");
    setMessage("");
    try {
      const response = await axios.post(`${API_BASE}/verify-otp`, {
        identifier,
        otp,
      });

      // Redirect on success
      handleSuccessRedirect(response.data.token, response.data.identifier);
    } catch (err) {
      const detail =
        err.response?.data?.detail || "Network Error (Check Backend/CORS)";
      setError(`Error verifying OTP: ${detail}`);
    }
  };

  const resetStage = () => {
    setStage("input");
    setIdentifier("");
    setOtp("");
    setMessage("");
    setError("");
  };

  const toggleMode = () => {
    setMode((prevMode) => (prevMode === "mobile" ? "email" : "mobile"));
    setIdentifier("");
    setOtp("");
    setMessage("");
    setError("");
    setStage("input");
  };

  const validateInput = () => {
    const value = identifier.trim();
    if (mode === "mobile") {
      const mobileRegex = /^\d{10,15}$/;
      return mobileRegex.test(value);
    } else {
      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      return emailRegex.test(value);
    }
  };

  const handleOtpChange = (value, index) => {
    if (!/^\d*$/.test(value)) return;
    const digit = value.slice(-1);

    const currentOtpArray = otp.padEnd(OTP_LENGTH, " ").split("");
    currentOtpArray[index] = digit;
    const newOtp = currentOtpArray.join("").trim();
    setOtp(newOtp);

    if (digit && index < OTP_LENGTH - 1) {
      otpInputRefs.current[index + 1].focus();
    }
  };

  const handleOtpKeyDown = (e, index) => {
    if (e.key === "Backspace") {
      if (!otp.split("")[index] && index > 0) {
        e.preventDefault();
        const newOtpArray = otp.padEnd(OTP_LENGTH, " ").split("");
        newOtpArray[index - 1] = " ";
        setOtp(newOtpArray.join("").trim());
        otpInputRefs.current[index - 1].focus();
      }
    }
    if (e.key === "Enter" && otp.length === OTP_LENGTH) {
      verifyOTP();
    }
  };

  const renderOtpInputs = () => {
    const otpArray = otp.padEnd(OTP_LENGTH, " ").split("");

    return Array.from({ length: OTP_LENGTH }).map((_, i) => (
      <input
        key={i}
        type="text"
        inputMode="numeric"
        maxLength="1"
        value={otpArray[i].trim() || ""}
        onChange={(e) => handleOtpChange(e.target.value, i)}
        onKeyDown={(e) => handleOtpKeyDown(e, i)}
        className="otp-input-box"
        ref={(el) => (otpInputRefs.current[i] = el)}
      />
    ));
  };

  const renderForm = () => {
    const isInputValid = validateInput();
    const isMobileMode = mode === "mobile";
    const toggleButtonText = isMobileMode ? "Use Email" : "Use Mobile";

    if (stage === "input") {
      return (
        <div className="otp-screen-container mobile-entry-screen">
          <header className="progress-header">
            <span className="step-indicator active">1</span>
            <span className="step-indicator">2</span>
            <span className="step-indicator">3</span>
          </header>
          <div className="content-area">
            <p className="toggle-mode-text" onClick={toggleMode}>
              {toggleButtonText}
            </p>

            <h2 className="screen-title">
              Enter your {isMobileMode ? "mobile number" : "email address"}
            </h2>

            <input
              ref={inputRef}
              type={isMobileMode ? "tel" : "email"}
              className="mobile-input"
              placeholder={
                isMobileMode ? "Ex: 8171568296" : "example@domain.com"
              }
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
              autoFocus
            />

            <p className="instruction-text">
              Tap Next to verify your account. A verification code will be sent
              to your {isMobileMode ? "phone" : "email"}.
            </p>
          </div>
          <footer className="footer-area">
            <button
              onClick={sendOTP}
              disabled={!isInputValid}
              className="action-button"
            >
              NEXT
            </button>
          </footer>
        </div>
      );
    }

    if (stage === "otp") {
      return (
        <div className="otp-screen-container otp-verification-screen">
          <header className="progress-header">
            <span className="step-indicator done">✔</span>
            <span className="step-indicator active">2</span>
            <span className="step-indicator">3</span>
          </header>
          <div className="content-area">
            <h2 className="screen-title">Enter the code that was sent to</h2>
            <p className="mobile-display">{identifier}</p>
            <div className="otp-input-group">{renderOtpInputs()}</div>
          </div>
          <footer className="footer-area">
            <button
              onClick={verifyOTP}
              disabled={otp.length !== OTP_LENGTH}
              className="action-button"
            >
              CONTINUE
            </button>
            <button onClick={resetStage} className="secondary-btn">
              Change {isMobileMode ? "Mobile Number" : "Email Address"}
            </button>
          </footer>
        </div>
      );
    }

    return null;
  };

  return (
    <div className="App-wrapper">
      <div className="app-logo-container">
        <img src={BrainLogo} alt="App Logo" className="app-logo" />
      </div>
      <div className="App">
        {renderForm()}
        {error && <div className="status-message error">{error}</div>}
        {message && stage === "otp" && (
          <div className="status-message info">{message}</div>
        )}
      </div>
    </div>
  );
}

export default App;
