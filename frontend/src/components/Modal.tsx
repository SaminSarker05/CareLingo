import { useEffect, useRef, type ReactNode } from 'react';

interface ModalProps {
  title: string;
  onClose: () => void;
  children: ReactNode;
}

/** Native dialog: the browser handles focus, Escape and blocking the page behind. */
export default function Modal({ title, onClose, children }: ModalProps) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current!;
    if (!dialog.open) dialog.showModal();
    // showModal() focuses the first button, which is Close; forms mark a better place to start
    dialog.querySelector<HTMLElement>('[data-autofocus]')?.focus();
    return () => dialog.close();
  }, []);
  return (
    <dialog
      ref={ref}
      aria-label={title}
      onCancel={e => { e.preventDefault(); onClose(); }}
      className="max-h-[92dvh] w-[min(30rem,calc(100vw-1.5rem))] overflow-y-auto rounded-3xl bg-paper p-6 sm:p-7"
    >
      <div className="mb-5 flex items-start justify-between gap-4">
        <h2 className="text-2xl font-bold">{title}</h2>
        <button type="button" onClick={onClose} className="link -mr-1 px-1 py-1 text-soft">Close</button>
      </div>
      {children}
    </dialog>
  );
}
