'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { Eye, EyeOff, Mail, Lock, User } from 'lucide-react';
import { useAuth } from '@/lib/hooks/useAuth';
import { registerSchema, type RegisterFormData } from '@/lib/validators/auth';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';

export function RegisterForm() {
  const [hydrated, setHydrated] = useState(false);
  useEffect(() => setHydrated(true), []);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const { register: registerUser, isRegisterLoading } = useAuth();

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
  });

  const onSubmit = (data: RegisterFormData) => {
    const { confirmPassword, ...registerData } = data;
    registerUser(registerData);
  };

  return (
    <Card className="w-full max-w-md">
      <CardHeader className="space-y-1">
        <CardTitle className="text-3xl font-bold text-center">ایجاد حساب کاربری</CardTitle>
        <CardDescription className="text-center">
          قبلاً ثبت‌نام کرده‌اید؟{' '}
          <Link href="/login" className="font-medium text-primary hover:underline">
            وارد شوید
          </Link>
        </CardDescription>
      </CardHeader>

      <CardContent>
        <form method="post" onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="full_name">نام و نام خانوادگی (اختیاری)</Label>
            <div className="relative">
              <User className="absolute right-3 top-3 h-5 w-5 text-gray-400" />
              <Input
                id="full_name"
                type="text"
                placeholder="نام خود را وارد کنید"
                className="pr-10"
                {...register('full_name')}
                disabled={isRegisterLoading || !hydrated}
              />
            </div>
            {errors.full_name && (
              <p className="text-sm text-destructive">{errors.full_name.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="email">ایمیل</Label>
            <div className="relative">
              <Mail className="absolute right-3 top-3 h-5 w-5 text-gray-400" />
              <Input
                id="email"
                type="email"
                placeholder="example@email.com"
                className="pr-10"
                {...register('email')}
                disabled={isRegisterLoading || !hydrated}
              />
            </div>
            {errors.email && (
              <p className="text-sm text-destructive">{errors.email.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="password">رمز عبور</Label>
            <div className="relative">
              <Lock className="absolute right-3 top-3 h-5 w-5 text-gray-400" />
              <Input
                id="password"
                type={showPassword ? 'text' : 'password'}
                placeholder="حداقل ۸ کاراکتر"
                className="pr-10 pl-10"
                {...register('password')}
                disabled={isRegisterLoading || !hydrated}
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute left-3 top-3 text-gray-400 hover:text-gray-600"
              >
                {showPassword ? (
                  <EyeOff className="h-5 w-5" />
                ) : (
                  <Eye className="h-5 w-5" />
                )}
              </button>
            </div>
            {errors.password && (
              <p className="text-sm text-destructive">{errors.password.message}</p>
            )}
          </div>

          <div className="space-y-2">
            <Label htmlFor="confirmPassword">تکرار رمز عبور</Label>
            <div className="relative">
              <Lock className="absolute right-3 top-3 h-5 w-5 text-gray-400" />
              <Input
                id="confirmPassword"
                type={showConfirmPassword ? 'text' : 'password'}
                placeholder="رمز عبور را دوباره وارد کنید"
                className="pr-10 pl-10"
                {...register('confirmPassword')}
                disabled={isRegisterLoading || !hydrated}
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                className="absolute left-3 top-3 text-gray-400 hover:text-gray-600"
              >
                {showConfirmPassword ? (
                  <EyeOff className="h-5 w-5" />
                ) : (
                  <Eye className="h-5 w-5" />
                )}
              </button>
            </div>
            {errors.confirmPassword && (
              <p className="text-sm text-destructive">{errors.confirmPassword.message}</p>
            )}
          </div>

          <div className="text-sm text-gray-600">
            <p>رمز عبور باید شامل موارد زیر باشد:</p>
            <ul className="mr-5 list-disc space-y-1">
              <li>حداقل ۸ کاراکتر</li>
              <li>حداقل یک حرف بزرگ</li>
              <li>حداقل یک حرف کوچک</li>
              <li>حداقل یک عدد</li>
            </ul>
          </div>

          <Button type="submit" className="w-full" disabled={isRegisterLoading || !hydrated}>
            {isRegisterLoading ? 'در حال ثبت‌نام...' : 'ثبت‌نام'}
          </Button>

          <p className="text-xs text-center text-gray-600">
            <Link href="/terms" className="text-primary hover:underline">Terms of use</Link>
            {' ? '}
            <Link href="/privacy" className="text-primary hover:underline">Privacy information</Link>
          </p>
        </form>
      </CardContent>
    </Card>
  );
}
