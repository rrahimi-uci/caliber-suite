import type { AssistantModelOption } from "@/api/assistantTypes";

export interface AssistantReasoningOption {
  value: string;
  label: string;
  description: string;
}

const ASSISTANT_REASONING_ALIASES: Record<string, string> = {
  default: "",
  none: "",
  minimal: "low",
  xhigh: "high",
};

export const ASSISTANT_REASONING_OPTIONS: AssistantReasoningOption[] = [
  {
    value: "",
    label: "Default",
    description: "Use the model's built-in reasoning effort.",
  },
  {
    value: "low",
    label: "Low",
    description: "Fast response with light reasoning effort.",
  },
  {
    value: "medium",
    label: "Medium",
    description: "Balanced reasoning effort for most work.",
  },
  {
    value: "high",
    label: "High",
    description: "More deliberate reasoning for complex changes.",
  },
];

export function normalizeAssistantReasoningValue(
  value: string | null | undefined,
): string {
  const normalized = (value ?? "").trim().toLowerCase();
  if (!normalized) return "";
  const alias = ASSISTANT_REASONING_ALIASES[normalized];
  if (alias !== undefined) return alias;
  return ASSISTANT_REASONING_OPTIONS.some((option) => option.value === normalized)
    ? normalized
    : "";
}

export function assistantReasoningLabel(value: string | null | undefined): string {
  const match = ASSISTANT_REASONING_OPTIONS.find(
    (option) => option.value === normalizeAssistantReasoningValue(value),
  );
  return match?.label ?? "Default";
}

export function assistantReasoningDescription(value: string | null | undefined): string {
  const match = ASSISTANT_REASONING_OPTIONS.find(
    (option) => option.value === normalizeAssistantReasoningValue(value),
  );
  return match?.description ?? "Use the model's built-in reasoning effort.";
}

export function assistantProviderLabel(provider: string | null | undefined): string {
  if (provider === "openai") return "OpenAI";
  if (provider === "anthropic") return "Anthropic";
  if (provider === "ollama") return "Ollama";
  return provider?.trim() || "Unknown";
}

export function assistantModelDisplayName(option: AssistantModelOption | null | undefined): string {
  return option?.name?.trim() || option?.id || "Model";
}

export function assistantCompactModelLabel(option: AssistantModelOption | null | undefined): string {
  if (!option) return "Model";

  const modelId = option.id.trim();
  const fallbackName = option.name?.trim() || modelId;
  const normalized = modelId.toLowerCase();

  if (normalized.startsWith("gpt-")) {
    return modelId.slice(4).replace(/-/g, " ");
  }
  if (normalized === "o3" || normalized === "o3-pro" || normalized === "o4-mini") {
    return modelId;
  }
  // claude-<family>-<major>[-<minor>][-<date>] → "Sonnet 5.5"; claude-3-5-<family> → "3.5 Sonnet".
  const claude = /^claude-(sonnet|opus|haiku|fable)-(\d+)(?:-(\d))?(?:-\d{8})?$/.exec(normalized);
  if (claude) {
    const family = claude[1]!.charAt(0).toUpperCase() + claude[1]!.slice(1);
    return `${family} ${claude[2]}${claude[3] ? `.${claude[3]}` : ""}`;
  }
  const legacy = /^claude-(\d)-(\d)-(sonnet|opus|haiku)/.exec(normalized);
  if (legacy) {
    return `${legacy[1]}.${legacy[2]} ${legacy[3]!.charAt(0).toUpperCase()}${legacy[3]!.slice(1)}`;
  }
  if (/^claude\s+/i.test(fallbackName)) {
    return fallbackName.replace(/^claude\s+/i, "");
  }
  if (/^gpt-/i.test(fallbackName)) {
    return fallbackName.replace(/^gpt-/i, "");
  }
  return fallbackName;
}
