"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { z } from "zod";

import { useAuth } from "@/components/providers/AppProviders";
import { ApiError } from "@/services/apiClient";
import { authService } from "@/services/authService";

const loginSchema = z.object({
  email: z.string().email("Email không hợp lệ"),
  password: z.string().min(1, "Vui lòng nhập mật khẩu"),
});

const registerSchema = z.object({
  full_name: z.string().min(2, "Họ tên tối thiểu 2 ký tự"),
  email: z.string().email("Email không hợp lệ"),
  password: z
    .string()
    .min(8, "Mật khẩu tối thiểu 8 ký tự")
    .regex(/[A-Za-z]/, "Mật khẩu phải có ít nhất 1 chữ cái")
    .regex(/[0-9]/, "Mật khẩu phải có ít nhất 1 chữ số"),
});

export default function LoginPage() {
  const { setSession } = useAuth();
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (mode === "login") {
      const parsed = loginSchema.safeParse({ email, password });
      if (!parsed.success) {
        setError(parsed.error.errors[0]?.message || "Dữ liệu không hợp lệ");
        return;
      }
      setSubmitting(true);
      try {
        const res = await authService.login(parsed.data);
        await setSession(res.access_token, res.user);
        router.push("/dashboard");
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Không thể kết nối máy chủ.");
      } finally {
        setSubmitting(false);
      }
    } else {
      const parsed = registerSchema.safeParse({ full_name: fullName, email, password });
      if (!parsed.success) {
        setError(parsed.error.errors[0]?.message || "Dữ liệu không hợp lệ");
        return;
      }
      setSubmitting(true);
      try {
        await authService.register(parsed.data);
        const res = await authService.login({ email: parsed.data.email, password: parsed.data.password });
        await setSession(res.access_token, res.user);
        router.push("/workspaces");
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Không thể đăng ký.");
      } finally {
        setSubmitting(false);
      }
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
      <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-8 shadow-sm">
        <div className="mb-6">
          <div className="flex items-center gap-2">
            <span className="flex h-7 w-7 items-center justify-center rounded-md bg-indigo-600 text-xs font-bold text-white">
              CO
            </span>
            <span className="text-sm font-semibold text-slate-900">CommerceOps AI</span>
          </div>
          <h1 className="mt-4 text-xl font-semibold text-slate-900">
            {mode === "login" ? "Đăng nhập hệ thống" : "Tạo tài khoản mới"}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Quản lý khách hàng, đơn hàng và ticket hỗ trợ đa workspace.
          </p>
        </div>

        {error && (
          <div role="alert" className="mb-4 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          {mode === "register" && (
            <div>
              <label htmlFor="full_name" className="mb-1 block text-xs font-medium text-slate-700">
                Họ và tên
              </label>
              <input
                id="full_name"
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                placeholder="Nguyễn Văn A"
              />
            </div>
          )}

          <div>
            <label htmlFor="email" className="mb-1 block text-xs font-medium text-slate-700">
              Email
            </label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              placeholder="owner@techgear.vn"
            />
          </div>

          <div>
            <label htmlFor="password" className="mb-1 block text-xs font-medium text-slate-700">
              Mật khẩu
            </label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              placeholder="••••••••"
            />
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {submitting
              ? "Đang xử lý..."
              : mode === "login"
                ? "Đăng nhập"
                : "Đăng ký & Tiếp tục"}
          </button>
        </form>

        <div className="mt-6 border-t border-slate-100 pt-4 text-center text-xs text-slate-500">
          {mode === "login" ? (
            <>
              Chưa có tài khoản?{" "}
              <button
                type="button"
                onClick={() => {
                  setMode("register");
                  setError(null);
                }}
                className="font-medium text-indigo-600 hover:underline"
              >
                Đăng ký ngay
              </button>
            </>
          ) : (
            <>
              Đã có tài khoản?{" "}
              <button
                type="button"
                onClick={() => {
                  setMode("login");
                  setError(null);
                }}
                className="font-medium text-indigo-600 hover:underline"
              >
                Đăng nhập
              </button>
            </>
          )}
        </div>
      </div>
    </main>
  );
}
