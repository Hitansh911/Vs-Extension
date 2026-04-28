import * as vscode from 'vscode';
import axios from 'axios';

export class ApiClient {
    private baseUrl: string;

    constructor() {
        this.baseUrl = vscode.workspace
            .getConfiguration('aiExplainer')
            .get('apiUrl', 'http://localhost:8000');
    }

    async explainCode(code: string): Promise<any> {
        const response = await axios.post(`${this.baseUrl}/api/v1/explain`, {
            code: code,
            language: 'python'
        });
        return response.data;
    }

    async detectErrors(code: string): Promise<any> {
        const response = await axios.post(`${this.baseUrl}/api/v1/detect-errors`, {
            code: code,
            language: 'python'
        });
        return response.data;
    }

    async suggestCode(code: string): Promise<any> {
        const response = await axios.post(`${this.baseUrl}/api/v1/suggest`, {
            code: code,
            language: 'python'
        });
        return response.data;
    }

    async addComments(code: string): Promise<any> {
        const response = await axios.post(`${this.baseUrl}/api/v1/comment`, {
            code: code,
            language: 'python'
        });
        return response.data;
    }
}