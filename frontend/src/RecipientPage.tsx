import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { recipientApi, prescriptionApi, callLogApi } from './api';
import type { Recipient, Prescription, CallLog } from './types';
import { LANGUAGES } from './types';
import AddPrescription from './AddPrescription';

export default function RecipientPage() {
  const { recipientId } = useParams<{ recipientId: string }>();
  const navigate = useNavigate();

  const [recipient, setRecipient] = useState<Recipient | null>(null);
  const [prescriptions, setPrescriptions] = useState<Prescription[]>([]);
  const [callLogs, setCallLogs] = useState<CallLog[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showAddPrescription, setShowAddPrescription] = useState(false);

  const fetchAll = async () => {
    if (!recipientId) return;
    try {
      const [rec, presc, logs] = await Promise.all([
        recipientApi.get(recipientId),
        prescriptionApi.listForRecipient(recipientId),
        callLogApi.listForRecipient(recipientId),
      ]);
      setRecipient(rec);
      setPrescriptions(presc);
      setCallLogs(logs);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAll();
  }, [recipientId]);

  const handleStatusChange = async (prescriptionId: string, status: Prescription['status']) => {
    try {
      await prescriptionApi.update(prescriptionId, { status });
      setPrescriptions(prev =>
        prev.map(p => p._id === prescriptionId ? { ...p, status } : p),
      );
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to update status');
    }
  };

  const handleDeletePrescription = async (prescriptionId: string) => {
    if (!confirm('Delete this prescription?')) return;
    try {
      await prescriptionApi.delete(prescriptionId);
      setPrescriptions(prev => prev.filter(p => p._id !== prescriptionId));
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to delete prescription');
    }
  };

  const getLanguageLabel = (code: string) =>
    LANGUAGES.find(l => l.value === code)?.label ?? code;

  const statusStyle = (status: Prescription['status']) => {
    if (status === 'active') return 'bg-green-100 text-green-800';
    if (status === 'paused') return 'bg-yellow-100 text-yellow-800';
    return 'bg-gray-100 text-gray-500';
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <p className="text-gray-400 text-sm">Loading...</p>
      </div>
    );
  }

  if (error || !recipient) {
    return (
      <div className="min-h-screen bg-gray-50 p-8">
        <p className="text-red-600 text-sm">{error || 'Recipient not found'}</p>
        <button onClick={() => navigate('/dashboard')} className="mt-4 text-sm text-gray-500 underline">
          Back to dashboard
        </button>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-4xl mx-auto px-6 py-8">
        {/* Back + Recipient header */}
        <button
          onClick={() => navigate('/dashboard')}
          className="text-sm text-gray-400 hover:text-gray-700 transition-colors mb-6 flex items-center gap-1"
        >
          ← Back to dashboard
        </button>

        <div className="bg-white rounded-lg border border-gray-200 p-6 mb-6">
          <h1 className="text-2xl font-bold text-gray-900">{recipient.name}</h1>
          <div className="flex flex-wrap gap-x-6 gap-y-1 mt-2 text-sm text-gray-500">
            <span>{recipient.phone}</span>
            <span>{getLanguageLabel(recipient.language)}</span>
            <span>{recipient.timezone}</span>
          </div>
        </div>

        {/* Prescriptions */}
        <section className="mb-8">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">Prescriptions</h2>
            <button
              onClick={() => setShowAddPrescription(true)}
              className="bg-black text-white px-4 py-2 rounded text-sm font-medium hover:bg-gray-800 transition-colors"
            >
              + Add Prescription
            </button>
          </div>

          {prescriptions.length === 0 ? (
            <div className="bg-white rounded-lg border border-gray-200 p-10 text-center text-gray-400 text-sm">
              No prescriptions yet — add one to start scheduling reminders.
            </div>
          ) : (
            <div className="space-y-3">
              {prescriptions.map(p => (
                <div key={p._id} className="bg-white rounded-lg border border-gray-200 p-5">
                  <div className="flex items-start gap-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1 flex-wrap">
                        <h3 className="font-semibold text-gray-900">{p.medication}</h3>
                        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${statusStyle(p.status)}`}>
                          {p.status}
                        </span>
                      </div>
                      <p className="text-gray-600 text-sm">Dosage: {p.dosage}</p>
                      {p.instructions && (
                        <p className="text-gray-500 text-sm">Instructions: {p.instructions}</p>
                      )}
                      {p.schedule.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-1.5">
                          {p.schedule.map((entry, i) => (
                            <span
                              key={i}
                              className="text-xs bg-gray-100 text-gray-600 px-2 py-1 rounded"
                            >
                              {entry.day} at {entry.time}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <select
                        value={p.status}
                        onChange={e => handleStatusChange(p._id, e.target.value as Prescription['status'])}
                        className="text-sm border border-gray-200 rounded px-2 py-1 text-gray-700 focus:outline-none focus:ring-1 focus:ring-black"
                      >
                        <option value="active">Active</option>
                        <option value="paused">Paused</option>
                        <option value="done">Done</option>
                      </select>
                      <button
                        onClick={() => handleDeletePrescription(p._id)}
                        className="text-gray-300 hover:text-red-500 text-xl leading-none transition-colors"
                        title="Delete prescription"
                      >
                        &times;
                      </button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Call Logs */}
        <section>
          <h2 className="text-lg font-semibold text-gray-900 mb-4">Call History</h2>
          {callLogs.length === 0 ? (
            <div className="bg-white rounded-lg border border-gray-200 p-10 text-center text-gray-400 text-sm">
              No calls placed yet.
            </div>
          ) : (
            <div className="bg-white rounded-lg border border-gray-200 overflow-hidden">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-gray-50 border-b border-gray-200">
                    <th className="text-left px-4 py-3 text-gray-600 font-medium">Date & Time</th>
                    <th className="text-left px-4 py-3 text-gray-600 font-medium">Scheduled For</th>
                    <th className="text-left px-4 py-3 text-gray-600 font-medium">Result</th>
                  </tr>
                </thead>
                <tbody>
                  {callLogs.map(log => (
                    <tr key={log._id} className="border-b border-gray-100 last:border-0">
                      <td className="px-4 py-3 text-gray-700">
                        {new Date(log.timestamp).toLocaleString()}
                      </td>
                      <td className="px-4 py-3 text-gray-500">
                        {log.day} at {log.scheduled_time}
                      </td>
                      <td className="px-4 py-3">
                        <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                          log.status === 'success'
                            ? 'bg-green-100 text-green-800'
                            : 'bg-red-100 text-red-700'
                        }`}>
                          {log.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      {showAddPrescription && recipientId && (
        <AddPrescription
          recipientId={recipientId}
          onClose={() => setShowAddPrescription(false)}
          onSuccess={() => {
            setShowAddPrescription(false);
            fetchAll();
          }}
        />
      )}
    </div>
  );
}
