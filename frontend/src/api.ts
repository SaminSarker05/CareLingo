import type { Call, PersonFields, Prescription, Recipient, RingingCall, ScheduleEntry, Settings } from './types';

export const SESSION_EXPIRED = 'carelingo:session-expired';

async function apiFetch<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const token = localStorage.getItem('token');
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;

  const offline = "Can't reach the CareLingo server. Check that it's running, then try again.";
  let res: Response;
  let data;
  try {
    res = await fetch(`/api${path}`, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
    data = await res.json();
  } catch {
    throw new Error(offline);
  }
  if (!res.ok) {
    if (res.status === 401 && token) window.dispatchEvent(new Event(SESSION_EXPIRED));
    throw new Error(data?.message ?? offline);
  }
  return data as T;
}

export const errorText = (err: unknown) => (err instanceof Error ? err.message : 'Something went wrong');

export const settingsApi = { get: () => apiFetch<Settings>('/settings') };

type Session = { token: string; name: string };
export const authApi = {
  register: (body: { name: string; email: string; password: string; phone: string; code: string }) =>
    apiFetch<Session>('/register', 'POST', body),
  login: (body: { email: string; password: string }) => apiFetch<Session>('/login', 'POST', body),
};

export const recipientApi = {
  list: () => apiFetch<Recipient[]>('/recipients'),
  get: (id: string) => apiFetch<Recipient>(`/recipients/${id}`),
  create: (body: PersonFields) => apiFetch<{ _id: string }>('/recipients', 'POST', body),
  update: (id: string, body: Partial<PersonFields>) => apiFetch<unknown>(`/recipients/${id}`, 'PUT', body),
  delete: (id: string) => apiFetch<unknown>(`/recipients/${id}`, 'DELETE'),
};

export interface MedicationFields {
  medication: string;
  dosage: string;
  instructions: string;
  schedule: ScheduleEntry[];
}
export const prescriptionApi = {
  create: (recipient_id: string, body: MedicationFields) =>
    apiFetch<Prescription>('/prescriptions', 'POST', { recipient_id, ...body }),
  update: (
    id: string,
    body: Partial<MedicationFields & Pick<Prescription, 'status' | 'dosage_translated' | 'instructions_translated'>>,
  ) => apiFetch<Prescription>(`/prescriptions/${id}`, 'PUT', body),
  delete: (id: string) => apiFetch<unknown>(`/prescriptions/${id}`, 'DELETE'),
  callNow: (id: string) => apiFetch<Call>(`/prescriptions/${id}/call`, 'POST'),
};

export const callApi = {
  history: (recipientId: string) => apiFetch<Call[]>(`/calls/recipient/${recipientId}`),
  next: () => apiFetch<RingingCall | null>('/calls/next', 'POST'),
  respond: (id: string, action: 'answer' | 'decline') => apiFetch<unknown>(`/calls/${id}/${action}`, 'POST'),
};
