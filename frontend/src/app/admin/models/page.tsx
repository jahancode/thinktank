'use client';

import { useEffect, useState, useCallback } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Switch } from '@/components/ui/switch';
import {
  Loader2,
  Search,
  Plus,
  Trash2,
  RefreshCw,
  Bot,
  DollarSign,
} from 'lucide-react';
import {
  getAdminModels,
  browseOpenRouterModels,
  addModel,
  updateModel,
  deleteModel,
} from '@/lib/api/admin';
import type { AdminTranslationModel, OpenRouterModel } from '@/lib/api/admin';

export default function ModelsPage() {
  // --- Enabled models state ---
  const [models, setModels] = useState<AdminTranslationModel[]>([]);
  const [loadingModels, setLoadingModels] = useState(true);

  // --- OpenRouter browse state ---
  const [search, setSearch] = useState('');
  const [searchInput, setSearchInput] = useState('');
  const [orModels, setOrModels] = useState<OpenRouterModel[]>([]);
  const [loadingOr, setLoadingOr] = useState(false);
  const [addingId, setAddingId] = useState<string | null>(null);

  // Track in-flight toggle/delete operations
  const [togglingId, setTogglingId] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  // --- Fetch admin models ---
  const fetchModels = useCallback(async () => {
    try {
      const data = await getAdminModels();
      setModels(data);
    } catch (error) {
      console.error('Failed to fetch models:', error);
    } finally {
      setLoadingModels(false);
    }
  }, []);

  useEffect(() => {
    fetchModels();
  }, [fetchModels]);

  // --- OpenRouter search with debounce ---
  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(searchInput);
    }, 400);
    return () => clearTimeout(timer);
  }, [searchInput]);

  useEffect(() => {
    if (!search) {
      setOrModels([]);
      return;
    }
    let cancelled = false;
    setLoadingOr(true);
    browseOpenRouterModels(search)
      .then((data) => {
        if (!cancelled) setOrModels(data);
      })
      .catch((err) => console.error('OpenRouter search failed:', err))
      .finally(() => {
        if (!cancelled) setLoadingOr(false);
      });
    return () => {
      cancelled = true;
    };
  }, [search]);

  // --- Handlers ---
  const handleToggle = async (model: AdminTranslationModel) => {
    setTogglingId(model.id);
    try {
      await updateModel(model.id, { is_enabled: !model.is_enabled });
      setModels((prev) =>
        prev.map((m) =>
          m.id === model.id ? { ...m, is_enabled: !m.is_enabled } : m
        )
      );
    } catch (error) {
      console.error('Failed to toggle model:', error);
    } finally {
      setTogglingId(null);
    }
  };

  const handleToggleFree = async (model: AdminTranslationModel) => {
    try {
      await updateModel(model.id, { is_free: !model.is_free });
      setModels((prev) =>
        prev.map((m) =>
          m.id === model.id ? { ...m, is_free: !m.is_free } : m
        )
      );
    } catch (error) {
      console.error('Failed to toggle free:', error);
    }
  };

  const handleDelete = async (model: AdminTranslationModel) => {
    setDeletingId(model.id);
    try {
      await deleteModel(model.id);
      setModels((prev) => prev.filter((m) => m.id !== model.id));
    } catch (error) {
      console.error('Failed to delete model:', error);
    } finally {
      setDeletingId(null);
    }
  };

  const handleAdd = async (orModel: OpenRouterModel) => {
    setAddingId(orModel.id);
    try {
      await addModel({
        model_id: orModel.id,
        display_name: orModel.name,
        pricing_prompt: orModel.pricing_prompt,
        pricing_completion: orModel.pricing_completion,
        context_length: orModel.context_length,
        is_free: orModel.is_free,
      });
      // Refresh models list
      await fetchModels();
    } catch (error) {
      console.error('Failed to add model:', error);
    } finally {
      setAddingId(null);
    }
  };

  // Models already added (by model_id)
  const existingIds = new Set(models.map((m) => m.model_id));

  if (loadingModels) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const enabledCount = models.filter((m) => m.is_enabled).length;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">Translation Models</h1>
          <p className="text-muted-foreground text-sm mt-1">
            {enabledCount} enabled / {models.length} total
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={fetchModels} className="gap-1.5">
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </Button>
      </div>

      {/* Section A: Enabled Models */}
      <div>
        <h2 className="text-lg font-semibold mb-3 flex items-center gap-2">
          <Bot className="h-5 w-5" />
          Managed Models
        </h2>

        {models.length === 0 ? (
          <Card>
            <CardContent className="p-6 text-center text-muted-foreground">
              No models configured. Search OpenRouter below to add models.
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-3">
            {models.map((model) => (
              <Card
                key={model.id}
                className={!model.is_enabled ? 'opacity-60' : ''}
              >
                <CardContent className="p-4">
                  <div className="flex items-center justify-between gap-4">
                    {/* Left: Model info */}
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="font-semibold text-sm">
                          {model.display_name}
                        </span>
                        <Badge variant="outline" className="text-xs font-mono">
                          {model.provider}
                        </Badge>
                        {model.is_free && (
                          <Badge
                            className="bg-green-100 text-green-800 hover:bg-green-100 cursor-pointer"
                            onClick={() => handleToggleFree(model)}
                          >
                            Free
                          </Badge>
                        )}
                        {!model.is_free && (
                          <Badge
                            variant="secondary"
                            className="cursor-pointer"
                            onClick={() => handleToggleFree(model)}
                          >
                            Paid
                          </Badge>
                        )}
                      </div>
                      <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
                        <span className="font-mono">{model.model_id}</span>
                        <span className="flex items-center gap-0.5">
                          <DollarSign className="h-3 w-3" />
                          {model.pricing_prompt}/{model.pricing_completion} per 1M
                        </span>
                        {model.context_length && (
                          <span>{(model.context_length / 1000).toFixed(0)}K ctx</span>
                        )}
                      </div>
                    </div>

                    {/* Right: Controls */}
                    <div className="flex items-center gap-3 shrink-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs text-muted-foreground">
                          {model.is_enabled ? 'Enabled' : 'Disabled'}
                        </span>
                        <Switch
                          checked={model.is_enabled}
                          onCheckedChange={() => handleToggle(model)}
                          disabled={togglingId === model.id}
                        />
                      </div>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => handleDelete(model)}
                        disabled={deletingId === model.id}
                        className="text-red-500 hover:text-red-700 hover:bg-red-50 h-8 w-8 p-0"
                      >
                        {deletingId === model.id ? (
                          <Loader2 className="h-4 w-4 animate-spin" />
                        ) : (
                          <Trash2 className="h-4 w-4" />
                        )}
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>

      {/* Section B: Browse OpenRouter */}
      <div>
        <h2 className="text-lg font-semibold mb-3 flex items-center gap-2">
          <Search className="h-5 w-5" />
          Browse OpenRouter Models
        </h2>

        <div className="relative mb-4">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder='Search models (e.g. "llama", "gemini", "claude")...'
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            className="pl-9"
          />
        </div>

        {!search && (
          <Card>
            <CardContent className="p-6 text-center text-muted-foreground text-sm">
              Type a search term to browse available models from OpenRouter.
            </CardContent>
          </Card>
        )}

        {search && loadingOr && (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
          </div>
        )}

        {search && !loadingOr && orModels.length === 0 && (
          <Card>
            <CardContent className="p-6 text-center text-muted-foreground text-sm">
              No models found for &ldquo;{search}&rdquo;.
            </CardContent>
          </Card>
        )}

        {search && !loadingOr && orModels.length > 0 && (
          <Card>
            <CardContent className="p-0">
              <div className="divide-y">
                {orModels.slice(0, 50).map((orModel) => {
                  const alreadyAdded = existingIds.has(orModel.id);
                  return (
                    <div
                      key={orModel.id}
                      className="flex items-center justify-between gap-4 px-4 py-3"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className="text-sm font-medium">
                            {orModel.name}
                          </span>
                          <Badge variant="outline" className="text-xs font-mono">
                            {orModel.provider}
                          </Badge>
                          {orModel.is_free && (
                            <Badge className="bg-green-100 text-green-800 hover:bg-green-100">
                              Free
                            </Badge>
                          )}
                        </div>
                        <div className="text-xs text-muted-foreground mt-0.5 flex items-center gap-3">
                          <span className="font-mono">{orModel.id}</span>
                          <span>
                            ${orModel.pricing_prompt}/${orModel.pricing_completion} per 1M
                          </span>
                          {orModel.context_length && (
                            <span>
                              {(orModel.context_length / 1000).toFixed(0)}K ctx
                            </span>
                          )}
                        </div>
                      </div>
                      <Button
                        size="sm"
                        variant={alreadyAdded ? 'secondary' : 'default'}
                        disabled={alreadyAdded || addingId === orModel.id}
                        onClick={() => handleAdd(orModel)}
                        className="gap-1.5 shrink-0"
                      >
                        {addingId === orModel.id ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Plus className="h-3.5 w-3.5" />
                        )}
                        {alreadyAdded ? 'Added' : 'Add'}
                      </Button>
                    </div>
                  );
                })}
              </div>
              {orModels.length > 50 && (
                <div className="px-4 py-2 text-xs text-muted-foreground text-center border-t">
                  Showing 50 of {orModels.length} results. Refine your search for more specific results.
                </div>
              )}
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
