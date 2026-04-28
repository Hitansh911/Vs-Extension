import * as vscode from 'vscode';
import { ApiClient } from '../services/apiClient';

export class ExplainCommand {
    private apiClient: ApiClient;

    constructor(context: vscode.ExtensionContext) {
        this.apiClient = new ApiClient();

        context.subscriptions.push(
            vscode.commands.registerCommand('ai-explainer.explain', this.execute.bind(this))
        );
    }

    private async execute() {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            vscode.window.showErrorMessage('No active editor found');
            return;
        }

        const selection = editor.selection;
        const code = editor.document.getText(selection.isEmpty ? undefined : selection);

        if (!code || !code.trim()) {
            vscode.window.showWarningMessage('Please select some code to explain');
            return;
        }

        await vscode.window.withProgress({
            location: vscode.ProgressLocation.Notification,
            title: "🤖 AI is analyzing your code...",
            cancellable: true
        }, async (progress) => {
            try {
                progress.report({ increment: 30, message: "Parsing code structure..." });

                const result = await this.apiClient.explainCode(code);

                progress.report({ increment: 70, message: "Rendering explanation..." });

                // ✅ Show result in output panel (explanation ≠ visualization)
                const outputChannel = vscode.window.createOutputChannel("AI Code Explainer");
                outputChannel.clear();
                outputChannel.appendLine("═══════════════════════════════════════");
                outputChannel.appendLine("  🤖 AI Code Explanation");
                outputChannel.appendLine("═══════════════════════════════════════\n");

                if (result?.summary) {
                    outputChannel.appendLine(`📋 Summary\n${result.summary}\n`);
                }

                if (result?.explanations && Array.isArray(result.explanations)) {
                    outputChannel.appendLine("📝 Line-by-Line Breakdown\n");
                    for (const item of result.explanations) {
                        outputChannel.appendLine(`Line ${item.line}:  ${item.code}`);
                        outputChannel.appendLine(`  ${item.emoji ?? "💡"} ${item.what_it_does}`);
                        if (item.simple_example) {
                            outputChannel.appendLine(`  📌 Example: ${item.simple_example}`);
                        }
                        outputChannel.appendLine("");
                    }
                }

                outputChannel.show(true);

                progress.report({ increment: 100, message: "Done!" });
                vscode.window.showInformationMessage('✅ Code explanation ready! Check the Output panel.');

            } catch (error) {
                vscode.window.showErrorMessage(`❌ Failed to explain code: ${(error as Error).message}`);
            }
        });
    }
}