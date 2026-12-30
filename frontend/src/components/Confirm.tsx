import Modal from './Modal';
import { Form } from './Form';

interface ConfirmProps {
  title: string;
  detail: string;
  action: string;
  onConfirm: () => Promise<void>;
  onClose: () => void;
}

export default function Confirm({ title, detail, action, onConfirm, onClose }: ConfirmProps) {
  return (
    <Modal title={title} onClose={onClose}>
      <Form submit={action} busy="Deleting..." onSubmit={onConfirm}>
        <p className="text-soft">{detail}</p>
      </Form>
    </Modal>
  );
}
