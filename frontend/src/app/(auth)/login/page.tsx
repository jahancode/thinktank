import { LoginForm } from '@/components/auth/LoginForm';

export default function LoginPage() {
  return (
    <div className="flex flex-col items-center justify-center">
      <div className="mb-8 text-center">
        <h1 className="mb-2 text-4xl font-bold text-gray-900">
          پلتفرم هوشمند اندیشکده‌ها
        </h1>
        <p className="text-gray-600">دسترسی به تحقیقات بین‌المللی با ترجمه فارسی</p>
      </div>
      <LoginForm />
    </div>
  );
}
