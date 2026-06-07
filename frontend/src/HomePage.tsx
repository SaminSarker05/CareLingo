import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import LoginModal from './components/LoginModal';
import SignUpForm from './SignUpForm';

type ModalType = 'login' | 'signup' | null;

export default function HomePage() {
  const { isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [modal, setModal] = useState<ModalType>(null);

  if (isAuthenticated) {
    navigate('/dashboard', { replace: true });
    return null;
  }

  return (
    <div className="min-h-screen bg-white">
      {/* Hero */}
      <div className="max-w-3xl mx-auto px-6 pt-24 pb-20 text-center">
        <h1 className="text-5xl font-bold text-gray-900 leading-tight mb-5">
          Medication reminders<br />in any language
        </h1>
        <p className="text-lg text-gray-500 mb-10 max-w-xl mx-auto leading-relaxed">
          CareLingo helps families ensure loved ones never miss a dose — delivering automated
          voice call reminders in the patient's native language.
        </p>
        <div className="flex gap-3 justify-center">
          <button
            onClick={() => setModal('signup')}
            className="bg-black text-white px-7 py-3 rounded-lg font-medium hover:bg-gray-800 transition-colors"
          >
            Get Started
          </button>
          <button
            onClick={() => setModal('login')}
            className="border border-gray-300 text-gray-700 px-7 py-3 rounded-lg font-medium hover:bg-gray-50 transition-colors"
          >
            Log In
          </button>
        </div>
      </div>

      {/* Features */}
      <div className="bg-gray-50 py-16">
        <div className="max-w-3xl mx-auto px-6 grid sm:grid-cols-3 gap-8 text-center">
          <div>
            <div className="text-3xl mb-3">🔔</div>
            <h3 className="font-semibold text-gray-900 mb-2">Guardian-Powered</h3>
            <p className="text-gray-500 text-sm leading-relaxed">
              Family members register as guardians and manage medication schedules for their loved ones.
            </p>
          </div>
          <div>
            <div className="text-3xl mb-3">🌍</div>
            <h3 className="font-semibold text-gray-900 mb-2">13+ Languages</h3>
            <p className="text-gray-500 text-sm leading-relaxed">
              Reminders are translated and delivered in the patient's native language via voice call.
            </p>
          </div>
          <div>
            <div className="text-3xl mb-3">📅</div>
            <h3 className="font-semibold text-gray-900 mb-2">Custom Schedules</h3>
            <p className="text-gray-500 text-sm leading-relaxed">
              Set specific days and times for each medication — as many reminders as needed.
            </p>
          </div>
        </div>
      </div>

      {modal === 'login' && (
        <LoginModal onClose={() => setModal(null)} onSwitchToSignUp={() => setModal('signup')} />
      )}
      {modal === 'signup' && (
        <SignUpForm onClose={() => setModal(null)} onSwitchToLogin={() => setModal('login')} />
      )}
    </div>
  );
}
