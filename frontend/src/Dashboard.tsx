import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { recipientApi } from './api';
import type { Recipient } from './types';
import { LANGUAGES } from './types';
import AddRecipientModal from './components/AddRecipientModal';

export default function Dashboard() {
  const navigate = useNavigate();
  const [recipients, setRecipients] = useState<Recipient[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showAddModal, setShowAddModal] = useState(false);

  const fetchRecipients = async () => {
    try {
      const data = await recipientApi.list();
      setRecipients(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load recipients');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecipients();
  }, []);

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!confirm('Delete this recipient and all their prescriptions?')) return;
    try {
      await recipientApi.delete(id);
      setRecipients(prev => prev.filter(r => r._id !== id));
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Failed to delete recipient');
    }
  };

  const getLanguageLabel = (code: string) =>
    LANGUAGES.find(l => l.value === code)?.label ?? code;

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-4xl mx-auto px-6 py-8">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Your Recipients</h1>
            <p className="text-gray-500 text-sm mt-1">Manage the people you're caring for</p>
          </div>
          <button
            onClick={() => setShowAddModal(true)}
            className="bg-black text-white px-4 py-2 rounded font-medium text-sm hover:bg-gray-800 transition-colors"
          >
            + Add Recipient
          </button>
        </div>

        {loading && <p className="text-gray-400 text-sm">Loading...</p>}
        {error && <p className="text-red-600 text-sm">{error}</p>}

        {!loading && !error && recipients.length === 0 && (
          <div className="text-center py-20 text-gray-400">
            <p className="text-4xl mb-3">👋</p>
            <p className="font-medium mb-1">No recipients yet</p>
            <p className="text-sm">Add someone to start scheduling medication reminders for them.</p>
          </div>
        )}

        <div className="grid gap-4 sm:grid-cols-2">
          {recipients.map(recipient => (
            <div
              key={recipient._id}
              onClick={() => navigate(`/recipients/${recipient._id}`)}
              className="bg-white rounded-lg border border-gray-200 p-5 cursor-pointer hover:border-gray-400 hover:shadow-sm transition-all"
            >
              <div className="flex items-start justify-between">
                <div>
                  <h2 className="font-semibold text-gray-900">{recipient.name}</h2>
                  <p className="text-gray-500 text-sm mt-1">{recipient.phone}</p>
                  <p className="text-gray-500 text-sm">{getLanguageLabel(recipient.language)}</p>
                  <p className="text-gray-400 text-xs mt-3">
                    {recipient.prescriptions.length} prescription
                    {recipient.prescriptions.length !== 1 ? 's' : ''}
                  </p>
                </div>
                <button
                  onClick={e => handleDelete(recipient._id, e)}
                  className="text-gray-300 hover:text-red-500 text-xl leading-none transition-colors p-1"
                  title="Delete recipient"
                >
                  &times;
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {showAddModal && (
        <AddRecipientModal
          onClose={() => setShowAddModal(false)}
          onSuccess={() => {
            setShowAddModal(false);
            fetchRecipients();
          }}
        />
      )}
    </div>
  );
}
