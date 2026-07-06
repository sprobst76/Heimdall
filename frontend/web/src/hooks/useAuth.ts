import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import api from '../api/client';
import type { LoginRequest, PasswordChangeRequest, ProfileUpdate, RegisterRequest, RegisterWithInvitationRequest, TokenResponse, User } from '../types';

// Tokens are httpOnly cookies set directly by the backend response — nothing
// to persist here. The JSON body still carries them too (for non-browser
// clients sharing these endpoints), we just don't use it.

export function useLogin() {
  return useMutation({
    mutationFn: async (data: LoginRequest) => {
      const res = await api.post<TokenResponse>('/auth/login', data);
      return res.data;
    },
  });
}

export function useRegister() {
  return useMutation({
    mutationFn: async (data: RegisterRequest) => {
      const res = await api.post<TokenResponse>('/auth/register', data);
      return res.data;
    },
  });
}

export function useRegisterWithInvitation() {
  return useMutation({
    mutationFn: async (data: RegisterWithInvitationRequest) => {
      const res = await api.post<TokenResponse>('/auth/register-with-invitation', data);
      return res.data;
    },
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  return () => {
    api.post('/auth/logout', {}).catch(() => {});
    queryClient.clear();
    window.location.href = '/login';
  };
}

export function useCurrentUser() {
  return useQuery({
    queryKey: ['auth', 'me'],
    queryFn: async () => {
      const res = await api.get<User>('/auth/me');
      return res.data;
    },
    staleTime: 5 * 60 * 1000,
    retry: false,
  });
}

export function useFamilyId(): string {
  const { data: user } = useCurrentUser();
  return user?.family_id ?? '';
}

export function useUpdateProfile() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: async (data: ProfileUpdate) => {
      const res = await api.put<User>('/auth/profile', data);
      return res.data;
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['auth', 'me'] }),
  });
}

export function useChangePassword() {
  return useMutation({
    mutationFn: (data: PasswordChangeRequest) =>
      api.put('/auth/password', data),
  });
}
