
import React, { useState } from 'react';
import { Sparkles, Mail, LockKeyhole, Eye, EyeOff, ArrowRight } from 'lucide-react';

export default function Login({ onLogin }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!email.trim() || !password) {
      setError('Please enter your email and password.');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const response = await fetch('/auth/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          email: email.trim(),
          password
        })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || 'Invalid email or password.');
      }

      if (!data.access_token) {
        throw new Error('Authentication response is incomplete.');
      }

      onLogin(data);
    } catch (err) {
      setError(err.message || 'Unable to sign in. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-card">

        <div className="login-brand">
          <span className="login-brand-mark">
            <Sparkles size={25} />
          </span>
          <span>
            resolve<span className="brand-light">ai</span>
            <small>SUPPORT WORKSPACE</small>
          </span>
        </div>

        <div className="login-heading">
          <div className="login-eyebrow">
            ADMINISTRATOR ACCESS
          </div>

          <h1>Welcome back</h1>

          <p>
            Sign in to manage your customer support
            workspace.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="login-form">

          <label htmlFor="admin-email">Work email</label>

          <div className="login-input-wrap">
            <Mail size={18} />
            <input
              id="admin-email"
              type="email"
              placeholder="admin@company.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="username"
              required
            />
          </div>

          <label htmlFor="admin-password">Password</label>

          <div className="login-input-wrap">
            <LockKeyhole size={18} />
            <input
              id="admin-password"
              type={showPassword ? 'text' : 'password'}
              placeholder="Enter your password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
            />

            <button
              type="button"
              className="password-toggle"
              onClick={() => setShowPassword(!showPassword)}
              aria-label={showPassword ? 'Hide password' : 'Show password'}
            >
              {showPassword
                ? <EyeOff size={17} />
                : <Eye size={17} />}
            </button>
          </div>

          {error && (
            <div className="login-error">
              {error}
            </div>
          )}

          <button
            type="submit"
            className="button button-primary login-submit"
            disabled={loading}
          >
            {loading ? 'Signing in...' : 'Sign in to workspace'}
            {!loading && <ArrowRight size={17} />}
          </button>

        </form>

        <div className="login-footer">
          <LockKeyhole size={14} />
          Authorized administrator access only
        </div>

      </div>

      <div className="login-bottom">
        © 2026 ResolveAI · Intelligent Customer Support
      </div>
    </div>
  );
}
