import { useEffect, useState } from "react";
import { OfficialTemplates } from "./OfficialTemplates";
import type { AplusFormat, AplusSettings } from "./types";

type PresetOptions = { settings: AplusSettings; count: number; visualTone: string; language: string };
type PersonalTemplate = PresetOptions & { id: string; name: string };

export const APLUS_FORMATS: Record<AplusFormat, string> = {
  advanced: "高级 A+ · 1464 × 600",
  basic: "普通 A+ · 970 × 600",
  mobile: "手机 A+ · 600 × 450",
};

async function templates(data?: PresetOptions & { name: string }) {
  const response = await fetch("/api/studio/aplus-templates", data ? {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
  } : undefined);
  const body = await response.json();
  if (!response.ok) throw Error(body.error || "个人 A+ 模板请求失败");
  return body;
}

export default function AplusPresets({ options, disabled, onApply }: {
  options: PresetOptions; disabled: boolean; onApply: (options: PresetOptions) => void;
}) {
  const [saved, setSaved] = useState<PersonalTemplate[]>([]);
  const [selected, setSelected] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [status, setStatus] = useState("");
  const [reload, setReload] = useState(0);
  const ids = options.settings.layoutTemplateIds;

  useEffect(() => {
    let active = true;
    templates().then(body => { if (active) { setSaved(body.templates); setError(""); } })
      .catch(error => { if (active) setError(error.message); });
    return () => { active = false; };
  }, [reload]);

  function apply() {
    const template = saved.find(row => row.id === selected);
    if (!template) return;
    onApply(template);
    setStatus(`已应用「${template.name}」，可按当前商品生成方案。`);
  }

  async function save() {
    setSaving(true);
    setError("");
    setStatus("");
    try {
      const { template } = await templates({ ...options, name });
      setSaved(rows => [template, ...rows]);
      setSelected(template.id);
      setName("");
      setStatus(`已保存「${template.name}」。`);
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setSaving(false);
    }
  }

  function selectLayout(id: string) {
    onApply({ ...options, settings: { ...options.settings, layoutTemplateIds: ids.includes(id)
      ? ids.filter(value => value !== id) : [...ids, id] } });
  }

  return <section aria-label="A+ 版式与个人模板">
    <div className="vs-toolbar">
      <label className="vs-compact-field">
        <span>A+ 输出尺寸</span>
        <select value={options.settings.format} disabled={disabled}
          onChange={event => onApply({ ...options, settings: { ...options.settings, format: event.target.value as AplusFormat } })}>
          {Object.entries(APLUS_FORMATS).map(([key, label]) => <option value={key} key={key}>{label}</option>)}
        </select>
      </label>
      <label className="vs-compact-field">
        <span>个人 A+ 模板</span>
        <select value={selected} onChange={event => setSelected(event.target.value)} disabled={disabled}>
          <option value="">选择个人模板</option>
          {saved.map(row => <option value={row.id} key={row.id}>{row.name} · {APLUS_FORMATS[row.settings.format]}</option>)}
        </select>
      </label>
      <button type="button" className="vs-button secondary" disabled={!selected || disabled} onClick={apply}>应用模板</button>
      <label className="vs-compact-field">
        <span>模板名称</span>
        <input value={name} maxLength={60} onChange={event => setName(event.target.value)} disabled={disabled || saving} />
      </label>
      <button type="button" className="vs-button secondary" onClick={() => void save()}
        disabled={!name.trim() || !ids.length || saving || disabled}>保存个人模板</button>
    </div>
    {status && <p role="status">{status}</p>}
    {error && <p role="alert">{error} <button type="button" onClick={() => setReload(value => value + 1)}>重新读取</button></p>}
    <OfficialTemplates kind="layout" aplus title="A+ 横版模板 · 71 个官方版式"
      description="按选择顺序用于图位。未选择时使用默认序列。个人模板保存版式、尺寸、张数、基调和语言。"
      disabled={disabled} maxSelected={options.count} selected={ids} onSelect={selectLayout} />
  </section>;
}
