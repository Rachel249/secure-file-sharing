// Main JavaScript for Secure File Sharing Platform

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // File Upload Functionality
    setupFileUpload();
    
    // Search functionality
    setupSearch();
    
    // Sort functionality
    setupSorting();
    
    // Password visibility toggle
    setupPasswordToggles();
    
    // Copy to clipboard functionality
    setupClipboardCopy();
    
    // File preview functionality
    setupFilePreview();
    
    // Dark mode toggle
    setupDarkModeToggle();
    
    // Auto-dismiss alerts after 5 seconds
    setTimeout(function() {
        const alerts = document.querySelectorAll('.alert-dismissible');
        alerts.forEach(function(alert) {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);
});

// File Upload Functionality
function setupFileUpload() {
    const uploadArea = document.getElementById('upload-area');
    const fileInput = document.getElementById('file-input');
    const filePreview = document.getElementById('file-preview');
    const fileForm = document.getElementById('upload-form');
    const encryptToggle = document.getElementById('encrypt-toggle');
    const passwordGroup = document.getElementById('password-group');
    
    if (!uploadArea || !fileInput) return;
    
    // Handle drag and drop events
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, preventDefaults, false);
    });
    
    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    ['dragenter', 'dragover'].forEach(eventName => {
        uploadArea.addEventListener(eventName, highlight, false);
    });
    
    ['dragleave', 'drop'].forEach(eventName => {
        uploadArea.addEventListener(eventName, unhighlight, false);
    });
    
    function highlight() {
        uploadArea.classList.add('highlight');
    }
    
    function unhighlight() {
        uploadArea.classList.remove('highlight');
    }
    
    // Handle file drop
    uploadArea.addEventListener('drop', handleDrop, false);
    
    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        fileInput.files = files;
        updateFilePreview(files);
    }
    
    // Handle file selection via input
    fileInput.addEventListener('change', function() {
        updateFilePreview(this.files);
    });
    
    // Update file preview
    function updateFilePreview(files) {
        if (!filePreview) return;
        
        filePreview.innerHTML = '';
        
        if (files.length > 0) {
            const file = files[0];
            const fileSize = formatFileSize(file.size);
            const fileType = getFileType(file.name);
            const fileIcon = getFileIcon(file.name);
            
            const previewHTML = `
                <div class="file-preview-item p-3 border rounded mb-3">
                    <div class="d-flex align-items-center">
                        <div class="file-icon me-3">
                            <i class="${fileIcon} fa-2x"></i>
                        </div>
                        <div class="file-info">
                            <h5 class="mb-1">${file.name}</h5>
                            <div class="text-muted small">${fileType} • ${fileSize}</div>
                        </div>
                    </div>
                </div>
            `;
            
            filePreview.innerHTML = previewHTML;
            filePreview.classList.remove('d-none');
        } else {
            filePreview.classList.add('d-none');
        }
    }
    
    // Toggle encryption password field
    if (encryptToggle && passwordGroup) {
        encryptToggle.addEventListener('change', function() {
            if (this.checked) {
                passwordGroup.classList.remove('d-none');
            } else {
                passwordGroup.classList.add('d-none');
            }
        });
    }
    
    // Form submission with loading indicator
    if (fileForm) {
        fileForm.addEventListener('submit', function(e) {
            const files = fileInput.files;
            if (files.length === 0) {
                e.preventDefault();
                showAlert('Please select a file to upload', 'danger');
                return;
            }
            
            if (encryptToggle && encryptToggle.checked) {
                const password = document.getElementById('encryption-password');
                if (!password || password.value.length < 8) {
                    e.preventDefault();
                    showAlert('Please enter a password with at least 8 characters', 'danger');
                    return;
                }
            }
            
            // Show loading spinner
            showLoadingSpinner();
        });
    }
}

// Search functionality
function setupSearch() {
    const searchInput = document.getElementById('search-input');
    const fileTable = document.getElementById('file-table');
    const fileRows = fileTable ? fileTable.querySelectorAll('tbody tr') : [];
    
    if (!searchInput || !fileTable) return;
    
    searchInput.addEventListener('input', function() {
        const searchTerm = this.value.toLowerCase();
        
        fileRows.forEach(function(row) {
            const fileName = row.querySelector('.file-name-text').textContent.toLowerCase();
            if (fileName.includes(searchTerm)) {
                row.classList.remove('d-none');
            } else {
                row.classList.add('d-none');
            }
        });
    });
}

// Sort functionality
function setupSorting() {
    const sortButtons = document.querySelectorAll('[data-sort]');
    const fileTable = document.getElementById('file-table');
    
    if (!fileTable || sortButtons.length === 0) return;
    
    sortButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            const sortBy = this.getAttribute('data-sort');
            const tbody = fileTable.querySelector('tbody');
            const rows = Array.from(tbody.querySelectorAll('tr'));
            
            // Toggle sort direction
            const currentDirection = this.getAttribute('data-direction') || 'asc';
            const newDirection = currentDirection === 'asc' ? 'desc' : 'asc';
            
            // Update button state
            sortButtons.forEach(btn => {
                btn.setAttribute('data-direction', '');
                btn.querySelector('i').className = 'fas fa-sort';
            });
            
            this.setAttribute('data-direction', newDirection);
            this.querySelector('i').className = newDirection === 'asc' ? 'fas fa-sort-up' : 'fas fa-sort-down';
            
            // Sort rows
            rows.sort(function(a, b) {
                let aValue, bValue;
                
                if (sortBy === 'name') {
                    aValue = a.querySelector('.file-name-text').textContent;
                    bValue = b.querySelector('.file-name-text').textContent;
                } else if (sortBy === 'size') {
                    aValue = parseInt(a.querySelector('[data-size]').getAttribute('data-size'));
                    bValue = parseInt(b.querySelector('[data-size]').getAttribute('data-size'));
                } else if (sortBy === 'type') {
                    aValue = a.querySelector('[data-type]').getAttribute('data-type');
                    bValue = b.querySelector('[data-type]').getAttribute('data-type');
                } else if (sortBy === 'date') {
                    aValue = new Date(a.querySelector('[data-date]').getAttribute('data-date'));
                    bValue = new Date(b.querySelector('[data-date]').getAttribute('data-date'));
                }
                
                if (newDirection === 'asc') {
                    return aValue > bValue ? 1 : -1;
                } else {
                    return aValue < bValue ? 1 : -1;
                }
            });
            
            // Reorder DOM
            rows.forEach(function(row) {
                tbody.appendChild(row);
            });
        });
    });
}

// Password visibility toggle
function setupPasswordToggles() {
    const toggleButtons = document.querySelectorAll('.password-toggle');
    
    toggleButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            const passwordInput = document.getElementById(this.getAttribute('data-target'));
            if (!passwordInput) return;
            
            const type = passwordInput.getAttribute('type') === 'password' ? 'text' : 'password';
            passwordInput.setAttribute('type', type);
            
            // Toggle icon
            const icon = this.querySelector('i');
            icon.classList.toggle('fa-eye');
            icon.classList.toggle('fa-eye-slash');
        });
    });
}

// Copy to clipboard functionality
function setupClipboardCopy() {
    const copyButtons = document.querySelectorAll('.copy-to-clipboard');
    
    copyButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            const textToCopy = this.getAttribute('data-clipboard');
            if (!textToCopy) return;
            
            navigator.clipboard.writeText(textToCopy).then(function() {
                // Show success feedback
                const originalHTML = button.innerHTML;
                button.innerHTML = '<i class="fas fa-check"></i>';
                button.classList.add('btn-success');
                button.classList.remove('btn-outline-primary');
                
                setTimeout(function() {
                    button.innerHTML = originalHTML;
                    button.classList.remove('btn-success');
                    button.classList.add('btn-outline-primary');
                }, 2000);
            });
        });
    });
}

// File preview functionality
function setupFilePreview() {
    const previewButtons = document.querySelectorAll('[data-preview]');
    
    previewButtons.forEach(function(button) {
        button.addEventListener('click', function() {
            const fileType = this.getAttribute('data-type');
            const previewUrl = this.getAttribute('data-preview');
            const fileName = this.getAttribute('data-filename');
            
            const modal = document.getElementById('previewModal');
            if (!modal) return;
            
            const modalTitle = modal.querySelector('.modal-title');
            const modalBody = modal.querySelector('.modal-body');
            
            modalTitle.textContent = fileName;
            
            // Clear previous content
            modalBody.innerHTML = '';
            
            // Add appropriate preview based on file type
            if (fileType === 'image') {
                modalBody.innerHTML = `<img src="${previewUrl}" class="img-fluid" alt="${fileName}">`;
            } else if (fileType === 'pdf') {
                modalBody.innerHTML = `<iframe src="${previewUrl}" width="100%" height="500" frameborder="0"></iframe>`;
            } else if (fileType === 'text') {
                // For text files, we'll need to fetch the content
                fetch(previewUrl)
                    .then(response => response.text())
                    .then(text => {
                        modalBody.innerHTML = `<pre class="text-preview">${escapeHtml(text)}</pre>`;
                    });
            } else {
                modalBody.innerHTML = `<div class="alert alert-info">Preview not available for this file type.</div>`;
            }
            
            // Show the modal
            const previewModal = new bootstrap.Modal(modal);
            previewModal.show();
        });
    });
}

// Dark mode toggle
function setupDarkModeToggle() {
    const darkModeToggle = document.getElementById('dark-mode-toggle');
    if (!darkModeToggle) return;
    
    // Check for saved preference
    const darkMode = localStorage.getItem('darkMode') === 'enabled';
    if (darkMode) {
        document.body.classList.add('dark-mode');
        darkModeToggle.checked = true;
    }
    
    darkModeToggle.addEventListener('change', function() {
        if (this.checked) {
            document.body.classList.add('dark-mode');
            localStorage.setItem('darkMode', 'enabled');
        } else {
            document.body.classList.remove('dark-mode');
            localStorage.setItem('darkMode', 'disabled');
        }
    });
}

// Helper Functions
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function getFileType(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    const imageExts = ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'svg'];
    const docExts = ['doc', 'docx', 'pdf', 'txt', 'rtf', 'md'];
    const spreadsheetExts = ['xls', 'xlsx', 'csv'];
    const presentationExts = ['ppt', 'pptx'];
    const archiveExts = ['zip', 'rar', '7z', 'tar', 'gz'];
    const audioExts = ['mp3', 'wav', 'ogg', 'flac'];
    const videoExts = ['mp4', 'avi', 'mov', 'wmv', 'mkv'];
    const codeExts = ['js', 'py', 'java', 'html', 'css', 'php', 'c', 'cpp', 'h'];
    
    if (imageExts.includes(ext)) return 'Image';
    if (docExts.includes(ext)) return 'Document';
    if (spreadsheetExts.includes(ext)) return 'Spreadsheet';
    if (presentationExts.includes(ext)) return 'Presentation';
    if (archiveExts.includes(ext)) return 'Archive';
    if (audioExts.includes(ext)) return 'Audio';
    if (videoExts.includes(ext)) return 'Video';
    if (codeExts.includes(ext)) return 'Code';
    
    return 'Other';
}

function getFileIcon(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    
    if (['jpg', 'jpeg', 'png', 'gif', 'bmp', 'svg'].includes(ext)) return 'fas fa-file-image text-primary';
    if (['pdf'].includes(ext)) return 'fas fa-file-pdf text-danger';
    if (['doc', 'docx', 'rtf'].includes(ext)) return 'fas fa-file-word text-primary';
    if (['xls', 'xlsx', 'csv'].includes(ext)) return 'fas fa-file-excel text-success';
    if (['ppt', 'pptx'].includes(ext)) return 'fas fa-file-powerpoint text-warning';
    if (['zip', 'rar', '7z', 'tar', 'gz'].includes(ext)) return 'fas fa-file-archive text-secondary';
    if (['mp3', 'wav', 'ogg', 'flac'].includes(ext)) return 'fas fa-file-audio text-info';
    if (['mp4', 'avi', 'mov', 'wmv', 'mkv'].includes(ext)) return 'fas fa-file-video text-danger';
    if (['txt', 'md'].includes(ext)) return 'fas fa-file-alt text-secondary';
    if (['js', 'py', 'java', 'html', 'css', 'php', 'c', 'cpp', 'h'].includes(ext)) return 'fas fa-file-code text-primary';
    
    return 'fas fa-file text-muted';
}

function showAlert(message, type = 'info') {
    const alertContainer = document.getElementById('alert-container');
    if (!alertContainer) return;
    
    const alert = document.createElement('div');
    alert.className = `alert alert-${type} alert-dismissible fade show`;
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    alertContainer.appendChild(alert);
    
    // Auto dismiss after 5 seconds
    setTimeout(function() {
        const bsAlert = new bootstrap.Alert(alert);
        bsAlert.close();
    }, 5000);
}

function showLoadingSpinner() {
    const spinnerHTML = `
        <div class="spinner-overlay">
            <div class="spinner-border text-light" role="status">
                <span class="visually-hidden">Loading...</span>
            </div>
        </div>
    `;
    
    const spinnerElement = document.createElement('div');
    spinnerElement.innerHTML = spinnerHTML;
    document.body.appendChild(spinnerElement.firstElementChild);
}

function escapeHtml(unsafe) {
    return unsafe
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}