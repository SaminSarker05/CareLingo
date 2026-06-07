export interface Guardian {
  _id: string;
  name: string;
  email: string;
  phone: string;
}

export interface Recipient {
  _id: string;
  guardian_id: string;
  name: string;
  phone: string;
  language: string;
  timezone: string;
  prescriptions: string[];
  call_logs: string[];
}

export interface ScheduleEntry {
  day: string;
  time: string;
}

export interface Prescription {
  _id: string;
  recipient_id: string;
  medication: string;
  dosage: string;
  instructions: string;
  schedule: ScheduleEntry[];
  status: 'active' | 'paused' | 'done';
}

export interface CallLog {
  _id: string;
  recipient_id: string;
  prescription_id: string;
  timestamp: string;
  status: 'success' | 'failed';
  call_sid: string | null;
  day: string;
  scheduled_time: string;
  date: string;
}

export const LANGUAGES = [
  { label: 'English (US)', value: 'en-US' },
  { label: 'Hindi', value: 'hi-IN' },
  { label: 'Mandarin Chinese', value: 'cmn-CN' },
  { label: 'Cantonese', value: 'yue-HK' },
  { label: 'Arabic', value: 'arb' },
  { label: 'Tamil', value: 'ta-IN' },
  { label: 'Vietnamese', value: 'vi-VN' },
  { label: 'Spanish', value: 'es-ES' },
  { label: 'French', value: 'fr-FR' },
  { label: 'German', value: 'de-DE' },
  { label: 'Portuguese (Brazil)', value: 'pt-BR' },
  { label: 'Korean', value: 'ko-KR' },
  { label: 'Japanese', value: 'ja-JP' },
] as const;

export const DAYS_OF_WEEK = [
  'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday',
] as const;

export const TIMEZONES = [
  { label: 'Eastern Time (US)', value: 'America/New_York' },
  { label: 'Central Time (US)', value: 'America/Chicago' },
  { label: 'Mountain Time (US)', value: 'America/Denver' },
  { label: 'Pacific Time (US)', value: 'America/Los_Angeles' },
  { label: 'UTC', value: 'UTC' },
  { label: 'London', value: 'Europe/London' },
  { label: 'Paris', value: 'Europe/Paris' },
  { label: 'Mumbai', value: 'Asia/Kolkata' },
  { label: 'Beijing / Shanghai', value: 'Asia/Shanghai' },
  { label: 'Hong Kong', value: 'Asia/Hong_Kong' },
  { label: 'Tokyo', value: 'Asia/Tokyo' },
  { label: 'Seoul', value: 'Asia/Seoul' },
  { label: 'Dubai', value: 'Asia/Dubai' },
  { label: 'Bogotá', value: 'America/Bogota' },
  { label: 'São Paulo', value: 'America/Sao_Paulo' },
] as const;
