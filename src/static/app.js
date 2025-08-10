// ContentScale AI Platform - Frontend JavaScript

class ContentScaleApp {
    constructor() {
        this.currentUser = null;
        this.generatedContent = null;
        this.isRawView = false;
        this.init();
    }

    init() {
        this.bindEvents();
        this.loadUserFromStorage();
    }

    bindEvents() {
        // Content generation form
        document.getElementById('contentForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.generateContent();
        });

        // Admin modal
        document.getElementById('adminBtn').addEventListener('click', () => {
            this.showAdminModal();
        });

        document.getElementById('closeAdminModal').addEventListener('click', () => {
            this.hideAdminModal();
        });

        document.getElementById('adminForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.handleAdminAction();
        });

        // Content actions
        document.getElementById('copyBtn').addEventListener('click', () => {
            this.copyContent();
        });

        document.getElementById('downloadBtn').addEventListener('click', () => {
            this.downloadContent();
        });

        document.getElementById('toggleView').addEventListener('click', () => {
            this.toggleContentView();
        });

        // Email input change
        document.getElementById('email').addEventListener('change', (e) => {
            this.loadUserCredits(e.target.value);
            this.loadContentHistory(e.target.value);
        });

        // Close modal when clicking outside
        document.getElementById('adminModal').addEventListener('click', (e) => {
            if (e.target.id === 'adminModal') {
                this.hideAdminModal();
            }
        });
    }

    async loadUserCredits(email) {
        if (!email) return;

        try {
            const response = await fetch(`/api/content/credits/${email}`);
            if (response.ok) {
                const data = await response.json();
                this.currentUser = data.user;
                document.getElementById('creditBalance').textContent = data.user.credits;
                localStorage.setItem('contentscale_user', JSON.stringify(data.user));
            }
        } catch (error) {
            console.error('Error loading user credits:', error);
        }
    }

    async loadContentHistory(email) {
        if (!email) return;

        try {
            const response = await fetch(`/api/content/history/${email}`);
            if (response.ok) {
                const data = await response.json();
                this.displayContentHistory(data.content_history);
            }
        } catch (error) {
            console.error('Error loading content history:', error);
        }
    }

    displayContentHistory(history) {
        const historyContainer = document.getElementById('contentHistory');
        
        if (!history || history.length === 0) {
            historyContainer.innerHTML = '<p class="text-gray-500 text-center py-8">No content generated yet.</p>';
            return;
        }

        historyContainer.innerHTML = history.map(item => `
            <div class="border rounded-lg p-4 hover:bg-gray-50 transition-all cursor-pointer" onclick="app.viewContent(${item.id})">
                <div class="flex justify-between items-start mb-2">
                    <h4 class="font-semibold text-gray-800 truncate">${this.truncateText(item.prompt, 60)}</h4>
                    <span class="text-xs text-gray-500 ml-2">${this.formatDate(item.created_at)}</span>
                </div>
                <div class="flex justify-between items-center text-sm text-gray-600">
                    <span class="capitalize">${item.content_type.replace('_', ' ')}</span>
                    <div class="flex space-x-4">
                        <span>Words: ${item.word_count || 'N/A'}</span>
                        <span>Quality: ${item.quality_score ? item.quality_score.toFixed(1) : 'N/A'}%</span>
                        <span>SEO: ${item.seo_score ? item.seo_score.toFixed(1) : 'N/A'}%</span>
                    </div>
                </div>
            </div>
        `).join('');
    }

    async viewContent(contentId) {
        try {
            const response = await fetch(`/api/content/content/${contentId}`);
            if (response.ok) {
                const content = await response.json();
                this.displayGeneratedContent({
                    content: content.generated_content,
                    metadata: {
                        word_count: content.word_count,
                        quality_score: content.quality_score,
                        seo_score: content.seo_score,
                        credits_used: content.credits_used
                    }
                });
            }
        } catch (error) {
            console.error('Error viewing content:', error);
            this.showNotification('Error loading content', 'error');
        }
    }

    async generateContent() {
        const formData = new FormData(document.getElementById('contentForm'));
        const data = {
            email: formData.get('email'),
            prompt: formData.get('prompt'),
            content_type: formData.get('contentType'),
            target_keywords: formData.get('keywords')
        };

        // Validate required fields
        if (!data.email || !data.prompt) {
            this.showNotification('Please fill in all required fields', 'error');
            return;
        }

        this.showProgress();

        try {
            const response = await fetch('/api/content/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (response.ok) {
                this.hideProgress();
                this.displayGeneratedContent(result);
                this.updateCredits(result.metadata.remaining_credits);
                this.loadContentHistory(data.email);
                this.showNotification('Content generated successfully!', 'success');
            } else {
                this.hideProgress();
                if (response.status === 402) {
                    this.showNotification(`Insufficient credits. Required: ${result.required_credits}, Available: ${result.available_credits}`, 'error');
                } else {
                    this.showNotification(result.error || 'Error generating content', 'error');
                }
            }
        } catch (error) {
            this.hideProgress();
            console.error('Error generating content:', error);
            this.showNotification('Network error. Please try again.', 'error');
        }
    }

    showProgress() {
        document.getElementById('progressSection').classList.remove('hidden');
        document.getElementById('contentResult').classList.add('hidden');
        
        // Simulate progress
        let progress = 0;
        const progressBar = document.getElementById('progressBar');
        const progressText = document.getElementById('progressText');
        
        const phases = [
            'Analyzing your request and planning content strategy...',
            'Conducting keyword research and competitive analysis...',
            'Generating high-quality content with AI models...',
            'Optimizing for SEO and AI search engines...',
            'Finalizing content and applying quality checks...'
        ];

        const interval = setInterval(() => {
            progress += Math.random() * 20;
            if (progress > 95) progress = 95;
            
            progressBar.style.width = `${progress}%`;
            
            const phaseIndex = Math.floor((progress / 100) * phases.length);
            if (phaseIndex < phases.length) {
                progressText.textContent = phases[phaseIndex];
            }
        }, 800);

        // Store interval to clear it later
        this.progressInterval = interval;
    }

    hideProgress() {
        if (this.progressInterval) {
            clearInterval(this.progressInterval);
        }
        document.getElementById('progressSection').classList.add('hidden');
        
        // Complete the progress bar
        document.getElementById('progressBar').style.width = '100%';
        document.getElementById('progressText').textContent = 'Content generation complete!';
    }

    displayGeneratedContent(result) {
        this.generatedContent = result.content;
        
        // Display metadata
        const metadata = result.metadata;
        document.getElementById('contentMetadata').innerHTML = `
            <div class="bg-blue-50 rounded-lg p-3 text-center">
                <div class="text-2xl font-bold text-blue-600">${metadata.word_count || 'N/A'}</div>
                <div class="text-sm text-gray-600">Words</div>
            </div>
            <div class="bg-green-50 rounded-lg p-3 text-center">
                <div class="text-2xl font-bold text-green-600">${metadata.quality_score ? metadata.quality_score.toFixed(1) : 'N/A'}%</div>
                <div class="text-sm text-gray-600">Quality Score</div>
            </div>
            <div class="bg-purple-50 rounded-lg p-3 text-center">
                <div class="text-2xl font-bold text-purple-600">${metadata.seo_score ? metadata.seo_score.toFixed(1) : 'N/A'}%</div>
                <div class="text-sm text-gray-600">SEO Score</div>
            </div>
            <div class="bg-orange-50 rounded-lg p-3 text-center">
                <div class="text-2xl font-bold text-orange-600">${metadata.credits_used || 'N/A'}</div>
                <div class="text-sm text-gray-600">Credits Used</div>
            </div>
        `;

        // Display content
        this.displayContent(result.content);
        document.getElementById('contentResult').classList.remove('hidden');
    }

    displayContent(content) {
        const contentDisplay = document.getElementById('contentDisplay');
        
        if (this.isRawView) {
            contentDisplay.innerHTML = `<pre class="whitespace-pre-wrap font-mono text-sm">${this.escapeHtml(content)}</pre>`;
        } else {
            // Convert markdown to HTML
            const html = marked.parse(content);
            contentDisplay.innerHTML = html;
            
            // Highlight code blocks
            if (window.Prism) {
                Prism.highlightAllUnder(contentDisplay);
            }
        }
    }

    toggleContentView() {
        this.isRawView = !this.isRawView;
        const toggleBtn = document.getElementById('toggleView');
        
        if (this.isRawView) {
            toggleBtn.innerHTML = '<i class="fas fa-eye"></i> View Formatted';
        } else {
            toggleBtn.innerHTML = '<i class="fas fa-code"></i> View Raw';
        }
        
        if (this.generatedContent) {
            this.displayContent(this.generatedContent);
        }
    }

    copyContent() {
        if (!this.generatedContent) return;
        
        navigator.clipboard.writeText(this.generatedContent).then(() => {
            this.showNotification('Content copied to clipboard!', 'success');
        }).catch(() => {
            this.showNotification('Failed to copy content', 'error');
        });
    }

    downloadContent() {
        if (!this.generatedContent) return;
        
        const blob = new Blob([this.generatedContent], { type: 'text/markdown' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `contentscale-ai-${Date.now()}.md`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
        
        this.showNotification('Content downloaded!', 'success');
    }

    showAdminModal() {
        document.getElementById('adminModal').classList.remove('hidden');
    }

    hideAdminModal() {
        document.getElementById('adminModal').classList.add('hidden');
        document.getElementById('adminForm').reset();
    }

    async handleAdminAction() {
        const formData = new FormData(document.getElementById('adminForm'));
        const data = {
            admin_key: formData.get('adminKey'),
            email: formData.get('userEmail'),
            amount: parseInt(formData.get('creditAmount'))
        };

        try {
            const response = await fetch('/api/admin/users/bulk/credits', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Admin-Key': data.admin_key
                },
                body: JSON.stringify({
                    email: data.email,
                    amount: data.amount,
                    admin_user: 'Admin Panel'
                })
            });

            const result = await response.json();

            if (response.ok) {
                this.showNotification(`Successfully added ${data.amount} credits to ${data.email}`, 'success');
                this.hideAdminModal();
                
                // Refresh credits if it's the current user
                const currentEmail = document.getElementById('email').value;
                if (currentEmail === data.email) {
                    this.loadUserCredits(currentEmail);
                }
            } else {
                this.showNotification(result.error || 'Admin action failed', 'error');
            }
        } catch (error) {
            console.error('Error in admin action:', error);
            this.showNotification('Network error. Please try again.', 'error');
        }
    }

    updateCredits(newBalance) {
        document.getElementById('creditBalance').textContent = newBalance;
        if (this.currentUser) {
            this.currentUser.credits = newBalance;
            localStorage.setItem('contentscale_user', JSON.stringify(this.currentUser));
        }
    }

    loadUserFromStorage() {
        const savedUser = localStorage.getItem('contentscale_user');
        if (savedUser) {
            this.currentUser = JSON.parse(savedUser);
            document.getElementById('creditBalance').textContent = this.currentUser.credits;
            document.getElementById('email').value = this.currentUser.email;
            this.loadContentHistory(this.currentUser.email);
        }
    }

    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 z-50 p-4 rounded-lg shadow-lg transition-all transform translate-x-full`;
        
        const bgColor = type === 'success' ? 'bg-green-500' : type === 'error' ? 'bg-red-500' : 'bg-blue-500';
        notification.className += ` ${bgColor} text-white`;
        
        notification.innerHTML = `
            <div class="flex items-center space-x-2">
                <i class="fas ${type === 'success' ? 'fa-check-circle' : type === 'error' ? 'fa-exclamation-circle' : 'fa-info-circle'}"></i>
                <span>${message}</span>
            </div>
        `;
        
        document.body.appendChild(notification);
        
        // Animate in
        setTimeout(() => {
            notification.classList.remove('translate-x-full');
        }, 100);
        
        // Animate out and remove
        setTimeout(() => {
            notification.classList.add('translate-x-full');
            setTimeout(() => {
                document.body.removeChild(notification);
            }, 300);
        }, 3000);
    }

    truncateText(text, maxLength) {
        return text.length > maxLength ? text.substring(0, maxLength) + '...' : text;
    }

    formatDate(dateString) {
        const date = new Date(dateString);
        return date.toLocaleDateString() + ' ' + date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Initialize the app when the DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.app = new ContentScaleApp();
});

