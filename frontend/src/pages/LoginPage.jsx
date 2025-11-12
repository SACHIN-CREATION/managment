import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { useAuth } from '../context/AuthContext';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { InputOTP, InputOTPGroup, InputOTPSlot } from '@/components/ui/input-otp';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const LoginPage = () => {
  const navigate = useNavigate();
  const { login } = useAuth();
  
  const [step, setStep] = useState('role'); // role, phone, otp, register
  const [role, setRole] = useState('');
  const [phone, setPhone] = useState('');
  const [otp, setOtp] = useState('');
  const [name, setName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [requiresRegistration, setRequiresRegistration] = useState(false);

  const handleRoleSelect = (selectedRole) => {
    setRole(selectedRole);
    setStep('phone');
    setError('');
  };

  const handleSendOTP = async () => {
    if (phone.length !== 10) {
      setError('Please enter a valid 10-digit phone number');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const response = await axios.post(`${BACKEND_URL}/api/auth/send-otp`, {
        phone: phone,
        role: role
      });

      if (response.data.requires_registration) {
        setRequiresRegistration(true);
      } else {
        setRequiresRegistration(false);
      }

      setStep('otp');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to send OTP');
    } finally {
      setLoading(false);
    }
  };

  const handleVerifyOTP = async () => {
    if (otp.length !== 6) {
      setError('Please enter a valid 6-digit OTP');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const response = await axios.post(`${BACKEND_URL}/api/auth/verify-otp`, {
        phone: phone,
        otp: otp,
        role: role
      });

      if (response.data.requires_registration) {
        setStep('register');
      } else {
        // User exists, auto-login
        login(response.data);
        navigate('/dashboard');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid OTP');
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async () => {
    if (!name.trim()) {
      setError('Please enter your name');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const response = await axios.post(`${BACKEND_URL}/api/auth/register`, {
        phone: phone,
        name: name,
        role: role
      });

      login(response.data);
      navigate('/dashboard');
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center p-4">
      <Card className="w-full max-w-md" data-testid="login-card">
        <CardHeader className="space-y-1">
          <CardTitle className="text-2xl font-bold text-center">
            🏢 Greenwood Society
          </CardTitle>
          <CardDescription className="text-center">
            {step === 'role' && 'Select your role to continue'}
            {step === 'phone' && 'Enter your phone number'}
            {step === 'otp' && 'Enter the OTP sent to your phone'}
            {step === 'register' && 'Complete your registration'}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {error && (
            <Alert variant="destructive" data-testid="error-alert">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          )}

          {step === 'role' && (
            <div className="space-y-3">
              <Button
                onClick={() => handleRoleSelect('chairman')}
                className="w-full h-20 text-lg"
                variant="outline"
                data-testid="chairman-role-button"
              >
                <div className="flex flex-col items-center">
                  <span className="text-2xl mb-1">👔</span>
                  <span>Chairman</span>
                </div>
              </Button>
              <Button
                onClick={() => handleRoleSelect('resident')}
                className="w-full h-20 text-lg"
                variant="outline"
                data-testid="resident-role-button"
              >
                <div className="flex flex-col items-center">
                  <span className="text-2xl mb-1">🏠</span>
                  <span>Resident</span>
                </div>
              </Button>
            </div>
          )}

          {step === 'phone' && (
            <div className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="phone">Phone Number</Label>
                <Input
                  id="phone"
                  type="tel"
                  placeholder="Enter 10-digit phone number"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value.replace(/\D/g, '').slice(0, 10))}
                  maxLength={10}
                  data-testid="phone-input"
                />
              </div>
              <Button
                onClick={handleSendOTP}
                disabled={loading || phone.length !== 10}
                className="w-full"
                data-testid="send-otp-button"
              >
                {loading ? 'Sending...' : 'Send OTP'}
              </Button>
              <Button
                onClick={() => setStep('role')}
                variant="ghost"
                className="w-full"
                data-testid="back-button"
              >
                Back
              </Button>
            </div>
          )}

          {step === 'otp' && (
            <div className="space-y-4">
              <div className="space-y-2">
                <Label>Enter OTP</Label>
                <div className="flex justify-center">
                  <InputOTP
                    maxLength={6}
                    value={otp}
                    onChange={setOtp}
                    data-testid="otp-input"
                  >
                    <InputOTPGroup>
                      <InputOTPSlot index={0} />
                      <InputOTPSlot index={1} />
                      <InputOTPSlot index={2} />
                      <InputOTPSlot index={3} />
                      <InputOTPSlot index={4} />
                      <InputOTPSlot index={5} />
                    </InputOTPGroup>
                  </InputOTP>
                </div>
                <p className="text-sm text-gray-600 text-center mt-2">
                  OTP sent to +91-{phone}
                </p>
              </div>
              <Button
                onClick={handleVerifyOTP}
                disabled={loading || otp.length !== 6}
                className="w-full"
                data-testid="verify-otp-button"
              >
                {loading ? 'Verifying...' : 'Verify OTP'}
              </Button>
              <Button
                onClick={() => setStep('phone')}
                variant="ghost"
                className="w-full"
                data-testid="change-phone-button"
              >
                Change Phone Number
              </Button>
            </div>
          )}

          {step === 'register' && (
            <div className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="name">Full Name</Label>
                <Input
                  id="name"
                  type="text"
                  placeholder="Enter your full name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  data-testid="name-input"
                />
              </div>
              <Button
                onClick={handleRegister}
                disabled={loading || !name.trim()}
                className="w-full"
                data-testid="register-button"
              >
                {loading ? 'Registering...' : 'Complete Registration'}
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default LoginPage;
