import { render, screen } from '@testing-library/react';
import { Header } from '@/components/layout/Header';

// usePathname is already mocked in jest.setup.js

describe('Header', () => {
  it('renders the logo with correct text', () => {
    render(<Header />);
    expect(screen.getByText('Test Automation Agent')).toBeInTheDocument();
  });

  it('renders navigation links', () => {
    render(<Header />);
    expect(screen.getByRole('link', { name: /generator/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /history/i })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /settings/i })).toBeInTheDocument();
  });

  it('logo links to /automation', () => {
    render(<Header />);
    const logoLink = screen.getByRole('link', { name: /test automation agent/i });
    expect(logoLink).toHaveAttribute('href', '/automation');
  });

  it('Generator link goes to /automation', () => {
    render(<Header />);
    const link = screen.getByRole('link', { name: /generator/i });
    expect(link).toHaveAttribute('href', '/automation');
  });

  it('History link goes to /automation/history', () => {
    render(<Header />);
    const link = screen.getByRole('link', { name: /history/i });
    expect(link).toHaveAttribute('href', '/automation/history');
  });

  it('Settings link goes to /settings/github-tokens', () => {
    render(<Header />);
    const link = screen.getByRole('link', { name: /settings/i });
    expect(link).toHaveAttribute('href', '/settings/github-tokens');
  });

  it('renders with correct structure', () => {
    const { container } = render(<Header />);
    expect(container.querySelector('header')).toBeInTheDocument();
    expect(container.querySelector('nav')).toBeInTheDocument();
  });
});
