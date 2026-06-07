import { useState } from 'react';
import Modal from './components/Modal';
import { prescriptionApi } from './api';
import { DAYS_OF_WEEK } from './types';
import type { ScheduleEntry } from './types';

interface AddPrescriptionProps {
  recipientId: string;
  onClose: () => void;
  onSuccess: () => void;
}

export default function AddPrescription({ recipientId, onClose, onSuccess }: AddPrescriptionProps) {
  const [medication, setMedication] = useState('');
  const [dosage, setDosage] = useState('');
  const [instructions, setInstructions] = useState('');
  const [schedule, setSchedule] = useState<ScheduleEntry[]>([{ day: 'Monday', time: '08:00' }]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const addEntry = () =>
    setSchedule(prev => [...prev, { day: 'Monday', time: '08:00' }]);

  const removeEntry = (index: number) =>
    setSchedule(prev => prev.filter((_, i) => i !== index));

  const updateEntry = (index: number, field: keyof ScheduleEntry, value: string) =>
    setSchedule(prev => prev.map((entry, i) => i === index ? { ...entry, [field]: value } : entry));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    if (schedule.length === 0) {
      setError('Add at least one schedule entry');
      return;
    }
    setLoading(true);
    try {
      await prescriptionApi.create({ recipient_id: recipientId, medication, dosage, instructions, schedule });
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create prescription');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal title="Add Prescription" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4">
        {error && (
          <p className="text-sm text-red-600 bg-red-50 rounded px-3 py-2">{error}</p>
        )}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Medication *</label>
          <input
            type="text"
            value={medication}
            onChange={e => setMedication(e.target.value)}
            className="w-full border border-gray-300 rounded px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-black"
            placeholder="e.g. Metformin"
            required
            autoFocus
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Dosage *</label>
          <input
            type="text"
            value={dosage}
            onChange={e => setDosage(e.target.value)}
            className="w-full border border-gray-300 rounded px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-black"
            placeholder="e.g. 500mg"
            required
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Instructions</label>
          <textarea
            value={instructions}
            onChange={e => setInstructions(e.target.value)}
            className="w-full border border-gray-300 rounded px-3 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-black resize-none"
            placeholder="e.g. Take with food and water"
            rows={2}
          />
        </div>
        <div>
          <div className="flex items-center justify-between mb-2">
            <label className="text-sm font-medium text-gray-700">Schedule</label>
            <button
              type="button"
              onClick={addEntry}
              className="text-sm text-black underline underline-offset-2 hover:opacity-70"
            >
              + Add time
            </button>
          </div>
          <div className="space-y-2">
            {schedule.map((entry, index) => (
              <div key={index} className="flex gap-2 items-center">
                <select
                  value={entry.day}
                  onChange={e => updateEntry(index, 'day', e.target.value)}
                  className="flex-1 border border-gray-300 rounded px-2 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-black"
                >
                  {DAYS_OF_WEEK.map(day => (
                    <option key={day} value={day}>{day}</option>
                  ))}
                </select>
                <input
                  type="time"
                  value={entry.time}
                  onChange={e => updateEntry(index, 'time', e.target.value)}
                  className="flex-1 border border-gray-300 rounded px-2 py-2 text-sm text-gray-900 focus:outline-none focus:ring-2 focus:ring-black"
                />
                {schedule.length > 1 && (
                  <button
                    type="button"
                    onClick={() => removeEntry(index)}
                    className="text-gray-300 hover:text-red-500 text-xl leading-none transition-colors"
                  >
                    &times;
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
        <button
          type="submit"
          disabled={loading}
          className="w-full bg-black text-white py-2 rounded font-medium text-sm hover:bg-gray-800 transition-colors disabled:opacity-50"
        >
          {loading ? 'Creating...' : 'Create Prescription'}
        </button>
      </form>
    </Modal>
  );
}
