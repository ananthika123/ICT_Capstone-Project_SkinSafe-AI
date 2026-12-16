
import { useState } from "react";
import { supabase, isSupabaseConfigured } from "../lib/supabase";

export default function Auth({ onAuthSuccess, onGuest }) {
  const [isLogin, setIsLogin] = useState(true);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");

    if (!isSupabaseConfigured || !supabase) {
      setMessage(
        "Supabase is not configured. Add VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY to frontend/.env to enable accounts, or continue as guest."
      );
      return;
    }

    if (password.length < 6) {
      setMessage("Password must contain at least 6 characters.");
      return;
    }

    if (!isLogin && !name.trim()) {
      setMessage("Please enter your name.");
      return;
    }

    setLoading(true);

    try {
      if (isLogin) {
        const { data, error } =
          await supabase.auth.signInWithPassword({
            email,
            password,
          });

        if (error) throw error;
        onAuthSuccess?.(data.user);
      } else {
        const { data, error } = await supabase.auth.signUp({
          email,
          password,
          options: {
            data: { full_name: name.trim() },
          },
        });

        if (error) throw error;

        if (data.session) {
          onAuthSuccess?.(data.user);
        } else {
          setMessage(
            "Registration successful! Please check your email to confirm your account."
          );
        }
      }
    } catch (error) {
      setMessage(error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <div className="glass-surface w-full max-w-md rounded-3xl p-8 shadow-xl">
        <div className="text-center mb-8">
          <div className="text-3xl mb-3">🌿</div>
          <h1 className="text-3xl font-bold text-[#344b38]">
            SkinSafe AI
          </h1>
          <p className="text-gray-500 mt-2">
            Your personal skincare assistant
          </p>
        </div>

        <h2 className="text-xl font-semibold text-gray-800 mb-2">
          {isLogin ? "Welcome Back" : "Create Your Account"}
        </h2>

        <p className="text-sm text-gray-500 mb-6">
          {isLogin
            ? "Log in to access your skincare profile."
            : "Create an account to save your skincare journey."}
        </p>

        <form onSubmit={handleSubmit} className="space-y-4">
          {!isLogin && (
            <input
              type="text"
              placeholder="Full name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full rounded-xl border p-3 outline-none focus:ring-2 focus:ring-[#718b69]"
              required
            />
          )}

          <input
            type="email"
            placeholder="Email address"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full rounded-xl border p-3 outline-none focus:ring-2 focus:ring-[#718b69]"
            required
          />

          <input
            type="password"
            placeholder="Password (minimum 6 characters)"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full rounded-xl border p-3 outline-none focus:ring-2 focus:ring-[#718b69]"
            required
          />

          {message && (
            <p className="text-sm text-center text-[#58764f]">
              {message}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-xl bg-[#718b69] py-3 font-semibold text-white hover:bg-[#5d7657] disabled:opacity-50"
          >
            {loading
              ? "Please wait..."
              : isLogin
              ? "Log In"
              : "Create Account"}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-gray-600">
          {isLogin
            ? "Don't have an account?"
            : "Already have an account?"}

          <button
            type="button"
            onClick={() => {
              setIsLogin(!isLogin);
              setMessage("");
            }}
            className="ml-2 font-semibold text-[#58764f]"
          >
            {isLogin ? "Sign Up" : "Log In"}
          </button>
        </p>

        {onGuest && (
          <button
            type="button"
            onClick={onGuest}
            className="mt-4 w-full rounded-xl border border-gray-200 py-2.5 text-sm font-medium text-gray-600 hover:bg-gray-50"
          >
            Back / Continue as Guest
          </button>
        )}
      </div>
    </div>
  );
}
