import { render, screen, fireEvent } from '@testing-library/react';
import { Modal } from '@/components/ui/Modal';

describe('Modal', () => {
  it('renders nothing when isOpen is false', () => {
    render(
      <Modal isOpen={false} onClose={jest.fn()} title="Test Modal">
        Content
      </Modal>
    );
    expect(screen.queryByText('Test Modal')).not.toBeInTheDocument();
    expect(screen.queryByText('Content')).not.toBeInTheDocument();
  });

  it('renders modal when isOpen is true', () => {
    render(
      <Modal isOpen={true} onClose={jest.fn()} title="Test Modal">
        Modal content
      </Modal>
    );
    expect(screen.getByText('Test Modal')).toBeInTheDocument();
    expect(screen.getByText('Modal content')).toBeInTheDocument();
  });

  it('renders title correctly', () => {
    render(
      <Modal isOpen={true} onClose={jest.fn()} title="My Title">
        Content
      </Modal>
    );
    expect(screen.getByRole('heading', { name: 'My Title' })).toBeInTheDocument();
  });

  it('renders children correctly', () => {
    render(
      <Modal isOpen={true} onClose={jest.fn()} title="Title">
        <p>Child paragraph</p>
        <button>Child button</button>
      </Modal>
    );
    expect(screen.getByText('Child paragraph')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Child button' })).toBeInTheDocument();
  });

  it('calls onClose when close button is clicked', () => {
    const handleClose = jest.fn();
    render(
      <Modal isOpen={true} onClose={handleClose} title="Title">
        Content
      </Modal>
    );
    // Find the X button (close button)
    const closeButtons = screen.getAllByRole('button');
    const closeButton = closeButtons.find(btn => btn.querySelector('svg'));
    fireEvent.click(closeButton!);
    expect(handleClose).toHaveBeenCalledTimes(1);
  });

  it('calls onClose when backdrop is clicked', () => {
    const handleClose = jest.fn();
    render(
      <Modal isOpen={true} onClose={handleClose} title="Title">
        Content
      </Modal>
    );
    // Click on backdrop (the fixed overlay with bg-black)
    const backdrop = document.querySelector('.bg-black.bg-opacity-50');
    fireEvent.click(backdrop!);
    expect(handleClose).toHaveBeenCalledTimes(1);
  });

  it('does not call onClose when modal content is clicked', () => {
    const handleClose = jest.fn();
    render(
      <Modal isOpen={true} onClose={handleClose} title="Title">
        <button>Click me</button>
      </Modal>
    );
    fireEvent.click(screen.getByRole('button', { name: 'Click me' }));
    expect(handleClose).not.toHaveBeenCalled();
  });

  it('applies small size correctly', () => {
    render(
      <Modal isOpen={true} onClose={jest.fn()} title="Title" size="sm">
        Content
      </Modal>
    );
    const modalContent = document.querySelector('.max-w-md');
    expect(modalContent).toBeInTheDocument();
  });

  it('applies medium size by default', () => {
    render(
      <Modal isOpen={true} onClose={jest.fn()} title="Title">
        Content
      </Modal>
    );
    const modalContent = document.querySelector('.max-w-lg');
    expect(modalContent).toBeInTheDocument();
  });

  it('applies large size correctly', () => {
    render(
      <Modal isOpen={true} onClose={jest.fn()} title="Title" size="lg">
        Content
      </Modal>
    );
    const modalContent = document.querySelector('.max-w-2xl');
    expect(modalContent).toBeInTheDocument();
  });
});
