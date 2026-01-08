import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Mail } from 'lucide-react';
import Link from 'next/link';

export default function ForgotPasswordPage() {
  return (
    <div className="flex flex-col items-center justify-center">
      <div className="mb-8 text-center">
        <h1 className="mb-2 text-4xl font-bold text-gray-900">
          بازیابی رمز عبور
        </h1>
        <p className="text-gray-600">ایمیل خود را وارد کنید تا لینک بازیابی برای شما ارسال شود</p>
      </div>

      <Card className="w-full max-w-md">
        <CardHeader className="space-y-1">
          <CardTitle className="text-2xl font-bold text-center">فراموشی رمز عبور</CardTitle>
          <CardDescription className="text-center">
            لینک بازیابی به ایمیل شما ارسال خواهد شد
          </CardDescription>
        </CardHeader>

        <CardContent>
          <form className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="email">ایمیل</Label>
              <div className="relative">
                <Mail className="absolute right-3 top-3 h-5 w-5 text-gray-400" />
                <Input
                  id="email"
                  type="email"
                  placeholder="example@email.com"
                  className="pr-10"
                />
              </div>
            </div>

            <Button type="submit" className="w-full">
              ارسال لینک بازیابی
            </Button>

            <div className="text-center">
              <Link href="/login" className="text-sm text-primary hover:underline">
                بازگشت به صفحه ورود
              </Link>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
