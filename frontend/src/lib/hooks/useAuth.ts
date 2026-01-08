import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import { authApi, type LoginCredentials, type RegisterData } from '@/lib/api/auth';
import { useAuthStore } from '@/lib/stores/authStore';

export function useAuth() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { user, isAuthenticated, isLoading, setUser, setLoading, logout: storeLogout } = useAuthStore();

  // Check auth state on mount
  useEffect(() => {
    // If no token exists, we're done loading
    if (!authApi.isAuthenticated()) {
      setLoading(false);
    }
  }, [setLoading]);

  // Fetch current user on mount if authenticated
  const { refetch } = useQuery({
    queryKey: ['currentUser'],
    queryFn: authApi.getCurrentUser,
    enabled: authApi.isAuthenticated() && !user,
    retry: false,
    onSuccess: (data) => {
      setUser(data);
    },
    onError: () => {
      storeLogout();
    },
  });

  // Login mutation
  const loginMutation = useMutation({
    mutationFn: authApi.login,
    onSuccess: async () => {
      const { data } = await refetch();
      if (data) {
        toast.success('خوش آمدید!', { description: 'ورود با موفقیت انجام شد' });
        router.push('/');
      }
    },
    onError: (error: any) => {
      toast.error('خطا در ورود', {
        description: error.response?.data?.detail || 'ایمیل یا رمز عبور اشتباه است',
      });
    },
  });

  // Register mutation
  const registerMutation = useMutation({
    mutationFn: authApi.register,
    onSuccess: async () => {
      const { data } = await refetch();
      if (data) {
        toast.success('حساب کاربری ایجاد شد!', {
          description: 'ثبت‌نام با موفقیت انجام شد',
        });
        router.push('/');
      }
    },
    onError: (error: any) => {
      toast.error('خطا در ثبت‌نام', {
        description: error.response?.data?.detail || 'لطفاً دوباره تلاش کنید',
      });
    },
  });

  // Logout mutation
  const logoutMutation = useMutation({
    mutationFn: authApi.logout,
    onSuccess: () => {
      storeLogout();
      queryClient.clear();
      toast.success('خروج موفق', { description: 'با موفقیت از حساب کاربری خارج شدید' });
      router.push('/login');
    },
  });

  const login = (credentials: LoginCredentials) => {
    loginMutation.mutate(credentials);
  };

  const register = (data: RegisterData) => {
    registerMutation.mutate(data);
  };

  const logout = () => {
    logoutMutation.mutate();
  };

  return {
    user,
    isAuthenticated,
    isLoading,
    login,
    register,
    logout,
    isLoginLoading: loginMutation.isPending,
    isRegisterLoading: registerMutation.isPending,
  };
}
