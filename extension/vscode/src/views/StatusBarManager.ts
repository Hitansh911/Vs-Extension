/// &lt;reference types="node" /&gt;
import * as vscode from 'vscode';

export class StatusBarManager {
    private statusBarItem: vscode.StatusBarItem;

    constructor() {
        this.statusBarItem = vscode.window.createStatusBarItem(
            vscode.StatusBarAlignment.Right,
            100
        );
        this.statusBarItem.text = "$(lightbulb) AI Explainer";
        this.statusBarItem.tooltip = "AI Code Explainer - Click to analyze code";
        this.statusBarItem.command = 'ai-explainer.analyze';
        this.statusBarItem.show();
    }

    updateStatus(message: string, isError: boolean = false) {
        if (isError) {
            this.statusBarItem.text = `$(error) ${message}`;
            this.statusBarItem.backgroundColor = new vscode.ThemeColor('statusBarItem.errorBackground');
        } else {
            this.statusBarItem.text = `$(check) ${message}`;
            this.statusBarItem.backgroundColor = undefined;
        }

        // Reset after 5 seconds
        globalThis.setTimeout(() => {
            this.statusBarItem.text = "$(lightbulb) AI Explainer";
            this.statusBarItem.backgroundColor = undefined;
        }, 5000);
    }

    dispose() {
        this.statusBarItem.dispose();
    }
}
// ← nothing below this line