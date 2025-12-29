import { render, screen, fireEvent } from '@testing-library/react';
import { TokenSelector } from '@/components/automation/TokenSelector';

// Mock the useGitHubTokens hook
jest.mock('@/hooks/automation/useGitHubTokens', () => ({
  useGitHubTokens: jest.fn(),
}));

import { useGitHubTokens } from '@/hooks/automation/useGitHubTokens';

const mockTokens = [
  { id: '1', name: 'Personal Token' },
  { id: '2', name: 'Work Token' },
];

describe('TokenSelector', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (useGitHubTokens as jest.Mock).mockReturnValue({
      tokens: mockTokens,
      isLoading: false,
    });
  });

  it('renders token selector with label', () => {
    render(
      <TokenSelector
        value={null}
        onChange={jest.fn()}
        onAddNew={jest.fn()}
      />
    );
    expect(screen.getByText('GitHub Token')).toBeInTheDocument();
  });

  it('renders all token options', () => {
    render(
      <TokenSelector
        value={null}
        onChange={jest.fn()}
        onAddNew={jest.fn()}
      />
    );
    expect(screen.getByRole('option', { name: 'Personal Token' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'Work Token' })).toBeInTheDocument();
  });

  it('shows loading state when loading', () => {
    (useGitHubTokens as jest.Mock).mockReturnValue({
      tokens: [],
      isLoading: true,
    });

    render(
      <TokenSelector
        value={null}
        onChange={jest.fn()}
        onAddNew={jest.fn()}
      />
    );
    expect(screen.getByRole('option', { name: 'Loading...' })).toBeInTheDocument();
  });

  it('calls onChange when token is selected', () => {
    const handleChange = jest.fn();
    render(
      <TokenSelector
        value={null}
        onChange={handleChange}
        onAddNew={jest.fn()}
      />
    );

    const select = screen.getByRole('combobox');
    fireEvent.change(select, { target: { value: '2' } });
    expect(handleChange).toHaveBeenCalledWith('2');
  });

  it('renders Add new token button', () => {
    render(
      <TokenSelector
        value={null}
        onChange={jest.fn()}
        onAddNew={jest.fn()}
      />
    );
    expect(screen.getByRole('button', { name: /add new token/i })).toBeInTheDocument();
  });

  it('calls onAddNew when Add new token button is clicked', () => {
    const handleAddNew = jest.fn();
    render(
      <TokenSelector
        value={null}
        onChange={jest.fn()}
        onAddNew={handleAddNew}
      />
    );

    fireEvent.click(screen.getByRole('button', { name: /add new token/i }));
    expect(handleAddNew).toHaveBeenCalledTimes(1);
  });

  it('displays error message when error prop is provided', () => {
    render(
      <TokenSelector
        value={null}
        onChange={jest.fn()}
        onAddNew={jest.fn()}
        error="Token is required"
      />
    );
    expect(screen.getByText('Token is required')).toBeInTheDocument();
  });

  it('disables select when loading', () => {
    (useGitHubTokens as jest.Mock).mockReturnValue({
      tokens: [],
      isLoading: true,
    });

    render(
      <TokenSelector
        value={null}
        onChange={jest.fn()}
        onAddNew={jest.fn()}
      />
    );
    expect(screen.getByRole('combobox')).toBeDisabled();
  });

  it('shows selected value', () => {
    render(
      <TokenSelector
        value="1"
        onChange={jest.fn()}
        onAddNew={jest.fn()}
      />
    );
    const select = screen.getByRole('combobox') as HTMLSelectElement;
    expect(select.value).toBe('1');
  });
});
