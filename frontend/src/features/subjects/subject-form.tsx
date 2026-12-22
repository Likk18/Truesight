import React, { useState } from 'react';
import { api } from '../../lib/api';
import { SubjectRead } from '../../types/api';
import { UserPlus } from 'lucide-react';

interface SubjectFormProps {
  onSubjectCreated: (subject: SubjectRead) => void;
}

export const SubjectForm: React.FC<SubjectFormProps> = ({ onSubjectCreated }) => {
  const [name, setName] = useState('');
  const [age, setAge] = useState<string>('');
  const [referenceLabel, setReferenceLabel] = useState('');
  const [context, setContext] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setError('Subject name is required.');
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const subject = await api.createSubject({
        name: name.trim(),
        age: age ? parseInt(age, 10) : null,
        reference_label: referenceLabel.trim() || null,
        context: context.trim() || null,
      });
      setName('');
      setAge('');
      setReferenceLabel('');
      setContext('');
      onSubjectCreated(subject);
    } catch (err: any) {
      setError(err.message || 'Failed to create subject');
    } finally {
      setLoading(false);
    }
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-card p-6 rounded-xl border border-border shadow-card space-y-4"
    >
      <div className="flex items-center gap-2">
        <UserPlus className="w-4 h-4 text-primary" aria-hidden="true" />
        <h3 className="text-base font-bold text-foreground">Create New Subject</h3>
      </div>
      {error && (
        <div className="p-3 bg-conflict/10 border border-conflict/30 text-conflict text-xs rounded-lg font-medium">
          {error}
        </div>
      )}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label htmlFor="subject-name" className="block text-xs font-semibold text-foreground mb-1.5">
            Subject Name *
          </label>
          <input
            id="subject-name"
            type="text"
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Asha Rao"
            className="w-full px-3 py-2 bg-background/60 border border-border rounded-lg text-sm text-foreground placeholder:text-muted-foreground/70"
          />
        </div>
        <div>
          <label htmlFor="subject-age" className="block text-xs font-semibold text-foreground mb-1.5">
            Age
          </label>
          <input
            id="subject-age"
            type="number"
            value={age}
            onChange={(e) => setAge(e.target.value)}
            placeholder="e.g. 34"
            className="w-full px-3 py-2 bg-background/60 border border-border rounded-lg text-sm text-foreground placeholder:text-muted-foreground/70 tabular-nums"
          />
        </div>
        <div>
          <label htmlFor="subject-ref" className="block text-xs font-semibold text-foreground mb-1.5">
            Reference Label
          </label>
          <input
            id="subject-ref"
            type="text"
            value={referenceLabel}
            onChange={(e) => setReferenceLabel(e.target.value)}
            placeholder="e.g. SR-01"
            className="w-full px-3 py-2 bg-background/60 border border-border rounded-lg text-sm text-foreground placeholder:text-muted-foreground/70"
          />
        </div>
        <div>
          <label htmlFor="subject-context" className="block text-xs font-semibold text-foreground mb-1.5">
            Context / Role
          </label>
          <input
            id="subject-context"
            type="text"
            value={context}
            onChange={(e) => setContext(e.target.value)}
            placeholder="e.g. Witness / Claimant"
            className="w-full px-3 py-2 bg-background/60 border border-border rounded-lg text-sm text-foreground placeholder:text-muted-foreground/70"
          />
        </div>
      </div>
      <div className="flex justify-end pt-2">
        <button
          type="submit"
          disabled={loading}
          className="px-4 py-2 bg-primary text-primary-foreground text-sm font-semibold rounded-lg shadow-card hover:bg-primary/90 disabled:opacity-50 transition-colors"
        >
          {loading ? 'Saving...' : 'Save Subject'}
        </button>
      </div>
    </form>
  );
};
