import * as vscode from "vscode";
import axios from "axios";

// ─────────────────────────────────────────────
// Types (mirror backend Pydantic models)
// ─────────────────────────────────────────────

interface ExecutionStep {
  line: number;
  code: string;
  variables: Record<string, unknown>;
  action: "assign" | "call" | "condition" | "loop" | "return" | "import" | "comment" | "unknown";
  note: string;
  branch_taken?: "true" | "false" | null;
  loop_iteration?: number | null;
}

interface VisualizeResponse {
  steps: ExecutionStep[];
  summary: string;
  total_steps: number;
}

// ─────────────────────────────────────────────
// Panel Manager
// ─────────────────────────────────────────────

export class VisualizationPanel {
  public static currentPanel: VisualizationPanel | undefined;
  private readonly _panel: vscode.WebviewPanel;
  private _steps: ExecutionStep[] = [];
  private _currentStep = 0;
  private _playInterval: ReturnType<typeof setInterval> | undefined;
  private _disposables: vscode.Disposable[] = [];

  // Decorator for highlighting the active line in the editor
  private static _lineDecoration = vscode.window.createTextEditorDecorationType({
    backgroundColor: new vscode.ThemeColor("editor.findMatchHighlightBackground"),
    isWholeLine: true,
    border: "1px solid",
    borderColor: new vscode.ThemeColor("editorWarning.foreground"),
  });

  private constructor(panel: vscode.WebviewPanel, private readonly _extensionUri: vscode.Uri) {
    this._panel = panel;
    this._panel.webview.html = this._buildHtml([]);

    // Handle messages from the webview
    this._panel.webview.onDidReceiveMessage(
      (message: { command: string }) => {
        switch (message.command) {
          case "next":
            this._go(this._currentStep + 1);
            break;
          case "prev":
            this._go(this._currentStep - 1);
            break;
          case "play":
            this._startPlay();
            break;
          case "pause":
            this._stopPlay();
            break;
          case "reset":
            this._stopPlay();
            this._go(0);
            break;
        }
      },
      null,
      this._disposables
    );

    this._panel.onDidDispose(() => this._dispose(), null, this._disposables);
  }

  // ── Static factory ──────────────────────────

  public static async createOrShow(extensionUri: vscode.Uri): Promise<void> {
    const column = vscode.window.activeTextEditor
      ? vscode.window.activeTextEditor.viewColumn! + 1
      : vscode.ViewColumn.Two;

    if (VisualizationPanel.currentPanel) {
      VisualizationPanel.currentPanel._panel.reveal(column);
      await VisualizationPanel.currentPanel._fetchAndLoad();
      return;
    }

    const panel = vscode.window.createWebviewPanel(
      "aiCodeVisualizer",
      "🔬 Code Execution Visualizer",
      column,
      {
        enableScripts: true,
        retainContextWhenHidden: true,
      }
    );

    VisualizationPanel.currentPanel = new VisualizationPanel(panel, extensionUri);
    await VisualizationPanel.currentPanel._fetchAndLoad();
  }

  // ── Data fetching ────────────────────────────

  private async _fetchAndLoad(): Promise<void> {
    const editor = vscode.window.activeTextEditor;
    if (!editor) {
      vscode.window.showWarningMessage("Open a Python file first.");
      return;
    }

    const code = editor.document.getText();
    if (!code.trim()) {
      vscode.window.showWarningMessage("The active file is empty.");
      return;
    }

    this._panel.title = "🔬 Visualizing...";

    try {
      const response = await axios.post<VisualizeResponse>(
        "http://localhost:8000/api/v1/code/visualize",
        { code },
        { timeout: 10_000 }
      );

      this._steps = response.data.steps;
      this._currentStep = 0;
      this._stopPlay();
      this._panel.title = "🔬 Code Execution Visualizer";
      this._render();
    } catch (err: unknown) {
      const msg = axios.isAxiosError(err)
        ? err.response?.data?.detail ?? err.message
        : String(err);
      vscode.window.showErrorMessage(`Visualizer error: ${msg}`);
      this._panel.title = "🔬 Visualizer (Error)";
    }
  }

  // ── Navigation ───────────────────────────────

  private _go(index: number): void {
    if (!this._steps.length) return;
    this._currentStep = Math.max(0, Math.min(index, this._steps.length - 1));
    this._render();
  }

  private _startPlay(): void {
    this._stopPlay();
    this._playInterval = setInterval(() => {
      if (this._currentStep >= this._steps.length - 1) {
        this._stopPlay();
        this._panel.webview.postMessage({ command: "playEnded" });
        return;
      }
      this._go(this._currentStep + 1);
    }, 900);
  }

  private _stopPlay(): void {
    if (this._playInterval) {
      clearInterval(this._playInterval);
      this._playInterval = undefined;
    }
  }

  // ── Editor line highlighting ─────────────────

  private _highlightLine(lineNumber: number): void {
    const editor = vscode.window.visibleTextEditors.find(
      (e) => e.document.languageId === "python"
    );
    if (!editor || lineNumber < 1) return;

    const lineIndex = lineNumber - 1;
    if (lineIndex >= editor.document.lineCount) return;

    const range = editor.document.lineAt(lineIndex).range;
    editor.setDecorations(VisualizationPanel._lineDecoration, [range]);
    editor.revealRange(range, vscode.TextEditorRevealType.InCenterIfOutsideViewport);
  }

  // ── Rendering ────────────────────────────────

  private _render(): void {
    if (!this._steps.length) return;

    const step = this._steps[this._currentStep];
    this._highlightLine(step.line);

    this._panel.webview.postMessage({
      command: "update",
      step,
      index: this._currentStep,
      total: this._steps.length,
    });
  }

  // ── HTML ─────────────────────────────────────

  private _buildHtml(steps: ExecutionStep[]): string {
    return /* html */ `
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Code Execution Visualizer</title>
<style>
  :root {
    --bg: var(--vscode-editor-background);
    --fg: var(--vscode-editor-foreground);
    --accent: var(--vscode-button-background);
    --accent-fg: var(--vscode-button-foreground);
    --border: var(--vscode-panel-border);
    --surface: var(--vscode-editorWidget-background);
    --green: #4ec9b0;
    --orange: #ce9178;
    --blue: #569cd6;
    --yellow: #dcdcaa;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: var(--bg);
    color: var(--fg);
    font-family: var(--vscode-font-family, 'Segoe UI', sans-serif);
    font-size: 13px;
    padding: 12px;
    height: 100vh;
    display: flex;
    flex-direction: column;
    gap: 10px;
    overflow: hidden;
  }

  /* ── Header ── */
  .header { display: flex; align-items: center; justify-content: space-between; flex-shrink: 0; }
  .title { font-size: 14px; font-weight: 600; opacity: 0.9; }
  .step-badge {
    background: var(--accent);
    color: var(--accent-fg);
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 11px;
    font-weight: 600;
  }

  /* ── Progress bar ── */
  .progress-wrap { background: var(--border); border-radius: 4px; height: 4px; flex-shrink: 0; }
  .progress-bar { background: var(--accent); border-radius: 4px; height: 4px; transition: width 0.3s; }

  /* ── Code card ── */
  .card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 10px 14px;
    flex-shrink: 0;
  }
  .card-label { font-size: 10px; text-transform: uppercase; letter-spacing: 0.08em; opacity: 0.5; margin-bottom: 6px; }
  .code-line {
    font-family: var(--vscode-editor-font-family, 'Courier New', monospace);
    font-size: 13px;
    background: var(--bg);
    padding: 6px 10px;
    border-radius: 4px;
    border-left: 3px solid var(--accent);
    white-space: pre-wrap;
    word-break: break-all;
  }
  .line-num { opacity: 0.4; font-size: 11px; margin-right: 8px; }

  /* ── Note ── */
  .note-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 10px 14px;
    font-size: 13px;
    line-height: 1.5;
    flex-shrink: 0;
  }

  /* ── Action badge ── */
  .action-badge {
    display: inline-block;
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    padding: 2px 8px;
    border-radius: 10px;
    margin-bottom: 8px;
  }
  .action-assign  { background: #264f35; color: var(--green); }
  .action-loop    { background: #3d3500; color: var(--yellow); }
  .action-condition { background: #3b2a00; color: var(--orange); }
  .action-call    { background: #1e3a5a; color: var(--blue); }
  .action-return  { background: #3d1a1a; color: #f48771; }
  .action-import  { background: #2a1a3d; color: #c586c0; }
  .action-unknown { background: #333; color: #aaa; }

  /* ── Variables ── */
  .vars-section { flex: 1; min-height: 0; display: flex; flex-direction: column; }
  .vars-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    gap: 8px;
    overflow-y: auto;
    flex: 1;
    padding: 2px;
  }
  .var-chip {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 8px 10px;
    font-family: var(--vscode-editor-font-family, monospace);
    font-size: 12px;
    transition: border-color 0.25s, background 0.25s;
  }
  .var-chip.changed { border-color: var(--green); background: #1a2d24; }
  .var-name { opacity: 0.6; font-size: 10px; margin-bottom: 3px; }
  .var-val { font-weight: 600; word-break: break-all; }

  /* ── Controls ── */
  .controls {
    display: flex;
    gap: 8px;
    flex-shrink: 0;
    flex-wrap: wrap;
  }
  button {
    background: var(--accent);
    color: var(--accent-fg);
    border: none;
    border-radius: 4px;
    padding: 6px 14px;
    font-size: 12px;
    cursor: pointer;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 4px;
    transition: opacity 0.15s;
  }
  button:hover { opacity: 0.85; }
  button:disabled { opacity: 0.35; cursor: default; }
  button.secondary {
    background: var(--surface);
    color: var(--fg);
    border: 1px solid var(--border);
  }
  #playBtn { background: #16825d; color: white; }
  #pauseBtn { background: #7d3c0a; color: white; display: none; }

  /* ── Empty state ── */
  .empty {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    flex: 1;
    opacity: 0.5;
    gap: 8px;
    font-size: 14px;
  }

  /* ── Branch indicator ── */
  .branch-tag {
    display: inline-block;
    font-size: 10px;
    font-weight: 700;
    padding: 1px 7px;
    border-radius: 8px;
    margin-left: 8px;
    vertical-align: middle;
  }
  .branch-true  { background: #16825d; color: white; }
  .branch-false { background: #7d3c0a; color: white; }
</style>
</head>
<body>

<div class="header">
  <span class="title">🔬 Execution Visualizer</span>
  <span class="step-badge" id="stepBadge">Loading…</span>
</div>

<div class="progress-wrap">
  <div class="progress-bar" id="progressBar" style="width:0%"></div>
</div>

<div class="card" id="codeCard">
  <div class="card-label">Current Line</div>
  <div class="code-line" id="codeLine"><span style="opacity:0.4">Waiting for data…</span></div>
</div>

<div class="note-card" id="noteCard">
  <span id="actionBadge" class="action-badge action-unknown">—</span>
  <span id="noteText">Press ▶ Play or use the controls below to start.</span>
  <span id="branchTag" class="branch-tag" style="display:none"></span>
</div>

<div class="vars-section">
  <div class="card-label" style="flex-shrink:0; padding: 4px 0">Variable State</div>
  <div class="vars-grid" id="varsGrid">
    <div class="empty">No variables yet</div>
  </div>
</div>

<div class="controls">
  <button id="resetBtn" class="secondary" title="Reset to start">⏮ Reset</button>
  <button id="prevBtn" class="secondary">◀ Prev</button>
  <button id="playBtn">▶ Play</button>
  <button id="pauseBtn">⏸ Pause</button>
  <button id="nextBtn">Next ▶</button>
</div>

<script>
  const vscode = acquireVsCodeApi();
  let prevVars = {};

  document.getElementById('prevBtn').onclick  = () => vscode.postMessage({ command: 'prev' });
  document.getElementById('nextBtn').onclick  = () => vscode.postMessage({ command: 'next' });
  document.getElementById('resetBtn').onclick = () => vscode.postMessage({ command: 'reset' });
  document.getElementById('playBtn').onclick  = () => {
    vscode.postMessage({ command: 'play' });
    document.getElementById('playBtn').style.display  = 'none';
    document.getElementById('pauseBtn').style.display = '';
  };
  document.getElementById('pauseBtn').onclick = () => {
    vscode.postMessage({ command: 'pause' });
    document.getElementById('pauseBtn').style.display = 'none';
    document.getElementById('playBtn').style.display  = '';
  };

  window.addEventListener('message', e => {
    const msg = e.data;

    if (msg.command === 'playEnded') {
      document.getElementById('pauseBtn').style.display = 'none';
      document.getElementById('playBtn').style.display  = '';
      return;
    }

    if (msg.command !== 'update') return;

    const { step, index, total } = msg;

    // Progress
    const pct = total > 1 ? (index / (total - 1)) * 100 : 100;
    document.getElementById('progressBar').style.width = pct + '%';
    document.getElementById('stepBadge').textContent = \`Step \${index + 1} / \${total}\`;

    // Code line
    document.getElementById('codeLine').innerHTML =
      \`<span class="line-num">\${step.line}</span>\${escHtml(step.code)}\`;

    // Action badge
    const badge = document.getElementById('actionBadge');
    const actionLabels = {
      assign: '📦 Assign', call: '📣 Call', condition: '🔀 Condition',
      loop: '🔁 Loop', return: '↩️ Return', import: '📥 Import',
      comment: '💬 Comment', unknown: '⚙️ Execute'
    };
    badge.textContent = actionLabels[step.action] || step.action;
    badge.className = \`action-badge action-\${step.action}\`;

    // Note
    document.getElementById('noteText').textContent = step.note || '';

    // Branch tag
    const bt = document.getElementById('branchTag');
    if (step.branch_taken && step.branch_taken !== 'unknown') {
      bt.textContent = step.branch_taken === 'true' ? '✓ TRUE branch' : '✗ FALSE branch';
      bt.className = 'branch-tag branch-' + step.branch_taken;
      bt.style.display = '';
    } else {
      bt.style.display = 'none';
    }

    // Variables
    const grid = document.getElementById('varsGrid');
    const vars = step.variables;
    const keys = Object.keys(vars);

    if (keys.length === 0) {
      grid.innerHTML = '<div class="empty">No variables yet</div>';
    } else {
      grid.innerHTML = keys.map(k => {
        const changed = JSON.stringify(prevVars[k]) !== JSON.stringify(vars[k]);
        return \`<div class="var-chip \${changed ? 'changed' : ''}">
          <div class="var-name">\${escHtml(k)}</div>
          <div class="var-val">\${escHtml(String(vars[k]))}</div>
        </div>\`;
      }).join('');
    }
    prevVars = { ...vars };
  });

  function escHtml(s) {
    return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  }
</script>
</body>
</html>`;
  }

  // ── Cleanup ──────────────────────────────────

  private _dispose(): void {
    this._stopPlay();
    // Clear editor decorations
    for (const editor of vscode.window.visibleTextEditors) {
      editor.setDecorations(VisualizationPanel._lineDecoration, []);
    }
    VisualizationPanel.currentPanel = undefined;
    this._panel.dispose();
    for (const d of this._disposables) d.dispose();
  }
}