import * as vscode from 'vscode';

export class ErrorHighlighter {
    private diagnosticCollection: vscode.DiagnosticCollection;

    constructor() {
        this.diagnosticCollection = vscode.languages.createDiagnosticCollection('ai-code-explainer');
    }

    /**
     * Accepts errors from either /detect-errors or /analyze endpoint.
     * Each error must have at minimum: { line: number, message: string }
     * Optional: { severity: "error" | "warning", fix: string, code: string }
     */
    highlightErrors(errors: any[]): void {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            return;
        }

        // Clear previous highlights first
        this.diagnosticCollection.clear();

        if (!errors || errors.length === 0) {
            return;
        }

        const diagnostics: vscode.Diagnostic[] = [];

        for (const error of errors) {
            // Guard: skip entries without a valid line number
            if (typeof error.line !== 'number' || error.line < 1) {
                continue;
            }

            const lineIndex = error.line - 1; // VS Code is 0-indexed
            const document = editor.document;

            // Guard: skip if line is out of range
            if (lineIndex >= document.lineCount) {
                continue;
            }

            const lineText = document.lineAt(lineIndex);

            // Highlight the whole line (trimmed content)
            const range = new vscode.Range(
                new vscode.Position(lineIndex, lineText.firstNonWhitespaceCharacterIndex),
                new vscode.Position(lineIndex, lineText.text.length)
            );

            // Build the message shown in the squiggly tooltip
            let message = error.message || 'Potential issue detected';
            if (error.fix) {
                message += `\n💡 Fix: ${error.fix}`;
            }

            // Map severity string to VS Code severity
            const severity = this.mapSeverity(error.severity);

            const diagnostic = new vscode.Diagnostic(range, message, severity);
            diagnostic.source = 'AI Code Explainer';

            // Add a code label so it shows in the Problems panel
            if (error.code) {
                diagnostic.code = `line: ${error.code}`;
            }

            diagnostics.push(diagnostic);
        }

        this.diagnosticCollection.set(editor.document.uri, diagnostics);
    }

    /**
     * Remove all squiggly highlights.
     */
    clear(): void {
        this.diagnosticCollection.clear();
    }

    /**
     * Clear highlights for a specific document URI.
     */
    clearForDocument(uri: vscode.Uri): void {
        this.diagnosticCollection.delete(uri);
    }

    private mapSeverity(severity?: string): vscode.DiagnosticSeverity {
        switch (severity?.toLowerCase()) {
            case 'error':
                return vscode.DiagnosticSeverity.Error;
            case 'warning':
                return vscode.DiagnosticSeverity.Warning;
            case 'info':
                return vscode.DiagnosticSeverity.Information;
            case 'hint':
                return vscode.DiagnosticSeverity.Hint;
            default:
                // Default to Warning for unknown severity so we don't over-alarm beginners
                return vscode.DiagnosticSeverity.Warning;
        }
    }

    dispose(): void {
        this.diagnosticCollection.dispose();
    }
}