import * as vscode from 'vscode';
import { VisualizationPanel } from '../views/VisualizationPanel';

export function visualizeCommand(context: vscode.ExtensionContext) {
    // ✅ Command ID matches package.json: "ai-explainer.showVisualization"
    return vscode.commands.registerCommand('ai-explainer.showVisualization', async () => {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showWarningMessage('Open a Python file first.');
            return;
        }

        await VisualizationPanel.createOrShow(context.extensionUri);
    });
}