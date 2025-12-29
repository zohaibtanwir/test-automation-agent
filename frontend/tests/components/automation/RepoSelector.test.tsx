import { render, screen, fireEvent } from '@testing-library/react';
import { RepoSelector } from '@/components/automation/RepoSelector';

// Mock the useRepositories hook
jest.mock('@/hooks/automation/useRepositories', () => ({
  useRepositories: jest.fn(),
}));

import { useRepositories } from '@/hooks/automation/useRepositories';

const mockRepositories = [
  {
    url: 'https://github.com/user/repo1',
    fullName: 'user/repo1',
    hasCachedAnalysis: true,
  },
  {
    url: 'https://github.com/user/repo2',
    fullName: 'user/repo2',
    hasCachedAnalysis: false,
  },
];

describe('RepoSelector', () => {
  const mockRefetch = jest.fn();

  beforeEach(() => {
    jest.clearAllMocks();
    (useRepositories as jest.Mock).mockReturnValue({
      repositories: mockRepositories,
      isLoading: false,
      refetch: mockRefetch,
    });
  });

  it('renders repository selector with label', () => {
    render(
      <RepoSelector
        tokenId="1"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByText('Repository')).toBeInTheDocument();
  });

  it('renders all repository options', () => {
    render(
      <RepoSelector
        tokenId="1"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByRole('option', { name: 'user/repo1' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'user/repo2' })).toBeInTheDocument();
  });

  it('shows loading state when loading', () => {
    (useRepositories as jest.Mock).mockReturnValue({
      repositories: [],
      isLoading: true,
      refetch: mockRefetch,
    });

    render(
      <RepoSelector
        tokenId="1"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByRole('option', { name: 'Loading repositories...' })).toBeInTheDocument();
  });

  it('calls onChange when repository is selected', () => {
    const handleChange = jest.fn();
    render(
      <RepoSelector
        tokenId="1"
        value={null}
        onChange={handleChange}
        onCreateNew={jest.fn()}
      />
    );

    const select = screen.getByRole('combobox');
    fireEvent.change(select, { target: { value: 'https://github.com/user/repo2' } });
    expect(handleChange).toHaveBeenCalledWith('https://github.com/user/repo2');
  });

  it('renders refresh button', () => {
    render(
      <RepoSelector
        tokenId="1"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByTitle('Refresh repositories')).toBeInTheDocument();
  });

  it('calls refetch when refresh button is clicked', () => {
    render(
      <RepoSelector
        tokenId="1"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );

    fireEvent.click(screen.getByTitle('Refresh repositories'));
    expect(mockRefetch).toHaveBeenCalledTimes(1);
  });

  it('renders Create new project button', () => {
    render(
      <RepoSelector
        tokenId="1"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByRole('button', { name: /create new project/i })).toBeInTheDocument();
  });

  it('calls onCreateNew when Create new project button is clicked', () => {
    const handleCreateNew = jest.fn();
    render(
      <RepoSelector
        tokenId="1"
        value={null}
        onChange={jest.fn()}
        onCreateNew={handleCreateNew}
      />
    );

    fireEvent.click(screen.getByRole('button', { name: /create new project/i }));
    expect(handleCreateNew).toHaveBeenCalledTimes(1);
  });

  it('shows cached indicator when selected repo has cached analysis', () => {
    render(
      <RepoSelector
        tokenId="1"
        value="https://github.com/user/repo1"
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByText('Cached')).toBeInTheDocument();
  });

  it('does not show cached indicator when selected repo has no cached analysis', () => {
    render(
      <RepoSelector
        tokenId="1"
        value="https://github.com/user/repo2"
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.queryByText('Cached')).not.toBeInTheDocument();
  });

  it('displays error message when error prop is provided', () => {
    render(
      <RepoSelector
        tokenId="1"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
        error="Repository is required"
      />
    );
    expect(screen.getByText('Repository is required')).toBeInTheDocument();
  });

  it('disables select when loading', () => {
    (useRepositories as jest.Mock).mockReturnValue({
      repositories: [],
      isLoading: true,
      refetch: mockRefetch,
    });

    render(
      <RepoSelector
        tokenId="1"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByRole('combobox')).toBeDisabled();
  });
});
