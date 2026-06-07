import type { Guardian, Recipient, Prescription, CallLog } from './types';

const BASE_URL = 'http://localhost:5000';

function getToken(): string | null {
  return localStorage.getItem('token');
}

async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> ?? {}),
  };
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers });
  const data = await res.json();
  if (!res.ok) throw new Error(data.message ?? 'Request failed');
  return data as T;
}

export const authApi = {
  register: (body: { name: string; email: string; password: string; phone: string }) =>
    apiFetch<{ token: string; name: string }>('/register', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  login: (body: { email: string; password: string }) =>
    apiFetch<{ token: string; name: string }>('/login', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
};

export const guardianApi = {
  getProfile: () => apiFetch<Guardian>('/guardians/me'),
};

export const recipientApi = {
  list: () => apiFetch<Recipient[]>('/recipients'),
  get: (id: string) => apiFetch<Recipient>(`/recipients/${id}`),
  create: (body: { name: string; phone: string; language: string; timezone: string }) =>
    apiFetch<{ _id: string; message: string }>('/recipients', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  update: (
    id: string,
    body: Partial<{ name: string; phone: string; language: string; timezone: string }>,
  ) =>
    apiFetch<{ message: string }>(`/recipients/${id}`, {
      method: 'PUT',
      body: JSON.stringify(body),
    }),
  delete: (id: string) =>
    apiFetch<{ message: string }>(`/recipients/${id}`, { method: 'DELETE' }),
};

export const prescriptionApi = {
  listForRecipient: (recipientId: string) =>
    apiFetch<Prescription[]>(`/prescriptions/recipient/${recipientId}`),
  create: (body: {
    recipient_id: string;
    medication: string;
    dosage: string;
    instructions: string;
    schedule: { day: string; time: string }[];
  }) =>
    apiFetch<{ _id: string; message: string }>('/prescriptions', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  update: (
    id: string,
    body: Partial<Pick<Prescription, 'medication' | 'dosage' | 'instructions' | 'schedule' | 'status'>>,
  ) =>
    apiFetch<{ message: string }>(`/prescriptions/${id}`, {
      method: 'PUT',
      body: JSON.stringify(body),
    }),
  delete: (id: string) =>
    apiFetch<{ message: string }>(`/prescriptions/${id}`, { method: 'DELETE' }),
};

export const callLogApi = {
  listForRecipient: (recipientId: string) =>
    apiFetch<CallLog[]>(`/call-logs/recipient/${recipientId}`),
};
