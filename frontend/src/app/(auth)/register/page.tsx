import { RegisterForm } from '@/components/auth/RegisterForm';

export default function RegisterPage() {
  return (
    <div className="flex flex-col items-center justify-center">
      <div className="mb-8 text-center">
        <h1 className="mb-2 text-4xl font-bold text-gray-900">
          پلتفرم هوشمند اندیشکده‌ها
        </h1>
        <p className="text-gray-600">عضویت رایگان و دسترسی به هزاران تحقیق</p>
      </div>
      <RegisterForm />
    </div>
  );
}
