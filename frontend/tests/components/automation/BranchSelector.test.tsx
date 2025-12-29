import { render, screen, fireEvent } from '@testing-library/react';
import { BranchSelector } from '@/components/automation/BranchSelector';

// Mock the useBranches hook
jest.mock('@/hooks/automation/useBranches', () => ({
  useBranches: jest.fn(),
}));

import { useBranches } from '@/hooks/automation/useBranches';

const mockBranches = [
  { name: 'main', isDefault: true, hasCachedAnalysis: true },
  { name: 'develop', isDefault: false, hasCachedAnalysis: false },
  { name: 'feature/new-feature', isDefault: false, hasCachedAnalysis: false },
];

describe('BranchSelector', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    (useBranches as jest.Mock).mockReturnValue({
      branches: mockBranches,
      isLoading: false,
    });
  });

  it('renders branch selector with label', () => {
    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByText('Base Branch')).toBeInTheDocument();
  });

  it('renders all branch options with default indicator', () => {
    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByRole('option', { name: 'main (default)' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'develop' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: 'feature/new-feature' })).toBeInTheDocument();
  });

  it('shows loading state when loading', () => {
    (useBranches as jest.Mock).mockReturnValue({
      branches: [],
      isLoading: true,
    });

    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByRole('option', { name: 'Loading branches...' })).toBeInTheDocument();
  });

  it('calls onChange when branch is selected', () => {
    const handleChange = jest.fn();
    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value={null}
        onChange={handleChange}
        onCreateNew={jest.fn()}
      />
    );

    const select = screen.getByRole('combobox');
    fireEvent.change(select, { target: { value: 'develop' } });
    expect(handleChange).toHaveBeenCalledWith('develop');
  });

  it('renders Create new button', () => {
    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByRole('button', { name: /create new/i })).toBeInTheDocument();
  });

  it('opens modal when Create new button is clicked', () => {
    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value="main"
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );

    fireEvent.click(screen.getByRole('button', { name: /create new/i }));
    expect(screen.getByText('Create New Branch')).toBeInTheDocument();
  });

  it('shows cached analysis indicator when branch has cached analysis', () => {
    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value="main"
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByText('Analysis cached')).toBeInTheDocument();
  });

  it('does not show cached indicator when branch has no cached analysis', () => {
    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value="develop"
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.queryByText('Analysis cached')).not.toBeInTheDocument();
  });

  it('displays error message when error prop is provided', () => {
    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
        error="Branch is required"
      />
    );
    expect(screen.getByText('Branch is required')).toBeInTheDocument();
  });

  it('disables select when loading', () => {
    (useBranches as jest.Mock).mockReturnValue({
      branches: [],
      isLoading: true,
    });

    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value={null}
        onChange={jest.fn()}
        onCreateNew={jest.fn()}
      />
    );
    expect(screen.getByRole('combobox')).toBeDisabled();
  });

  it('calls onCreateNew when Create Branch is clicked with valid data', () => {
    const handleCreateNew = jest.fn();
    render(
      <BranchSelector
        tokenId="1"
        repoUrl="https://github.com/user/repo"
        value="main"
        onChange={jest.fn()}
        onCreateNew={handleCreateNew}
      />
    );

    // Open modal
    fireEvent.click(screen.getByRole('button', { name: /create new/i }));

    // Enter branch name
    const input = screen.getByPlaceholderText('feature/my-feature');
    fireEvent.change(input, { target: { value: 'feature/test' } });

    // Click create
    fireEvent.click(screen.getByRole('button', { name: /create branch/i }));

    expect(handleCreateNew).toHaveBeenCalledWith('feature/test', 'main');
  });
});
