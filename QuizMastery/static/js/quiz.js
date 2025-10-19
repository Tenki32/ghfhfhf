// Quiz Platform JavaScript functionality

class QuizTimer {
    constructor(options) {
        this.quizId = options.quizId;
        this.totalTime = options.totalTime;
        this.warningTime = options.warningTime || 60;
        this.onWarning = options.onWarning || function() {};
        this.onTimeUp = options.onTimeUp || function() {};
        
        this.timeRemaining = this.totalTime;
        this.isRunning = false;
        this.warningShown = false;
        
        this.init();
    }
    
    init() {
        this.updateDisplay();
        this.start();
        
        // Check server time occasionally
        setInterval(() => {
            this.syncWithServer();
        }, 30000); // Every 30 seconds
    }
    
    start() {
        if (this.isRunning) return;
        
        this.isRunning = true;
        this.interval = setInterval(() => {
            this.tick();
        }, 1000);
    }
    
    stop() {
        this.isRunning = false;
        if (this.interval) {
            clearInterval(this.interval);
        }
    }
    
    tick() {
        this.timeRemaining--;
        this.updateDisplay();
        
        // Warning time
        if (this.timeRemaining <= this.warningTime && !this.warningShown) {
            this.warningShown = true;
            this.onWarning();
        }
        
        // Time up
        if (this.timeRemaining <= 0) {
            this.stop();
            this.onTimeUp();
        }
    }
    
    updateDisplay() {
        const minutes = Math.floor(this.timeRemaining / 60);
        const seconds = this.timeRemaining % 60;
        
        const display = document.getElementById('time-display');
        if (display) {
            display.textContent = `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
            
            // Change color based on time remaining
            const timer = document.getElementById('timer');
            if (timer) {
                timer.className = 'h4 mb-0';
                if (this.timeRemaining <= 60) {
                    timer.classList.add('text-danger');
                    display.classList.add('timer-warning');
                } else if (this.timeRemaining <= 300) {
                    timer.classList.add('text-warning');
                } else {
                    timer.classList.add('text-primary');
                }
            }
        }
    }
    
    syncWithServer() {
        if (!this.quizId) return;
        
        fetch(`/api/quiz_timer/${this.quizId}`)
            .then(response => response.json())
            .then(data => {
                if (data.remaining !== undefined) {
                    this.timeRemaining = data.remaining;
                    this.updateDisplay();
                }
            })
            .catch(error => {
                console.log('Timer sync failed:', error);
            });
    }
}

class QuizProgressTracker {
    constructor(options) {
        this.totalQuestions = options.totalQuestions;
        this.onProgressUpdate = options.onProgressUpdate || function() {};
        
        this.init();
    }
    
    init() {
        // Add event listeners to all radio buttons
        document.querySelectorAll('input[type="radio"]').forEach(radio => {
            radio.addEventListener('change', () => {
                this.updateProgress();
            });
        });
        
        // Initial progress update
        this.updateProgress();
    }
    
    updateProgress() {
        const answered = this.getAnsweredQuestions();
        
        // Update progress bar
        const progressBar = document.getElementById('progress-bar');
        if (progressBar) {
            const percentage = (answered / this.totalQuestions) * 100;
            progressBar.style.width = `${percentage}%`;
            
            // Change color based on progress
            progressBar.className = 'progress-bar';
            if (percentage === 100) {
                progressBar.classList.add('bg-success');
            } else if (percentage >= 50) {
                progressBar.classList.add('bg-info');
            } else {
                progressBar.classList.add('bg-warning');
            }
        }
        
        // Update question navigation
        this.updateQuestionNavigation();
        
        // Call progress update callback
        this.onProgressUpdate(answered, this.totalQuestions);
    }
    
    getAnsweredQuestions() {
        const questionNames = new Set();
        document.querySelectorAll('input[type="radio"]:checked').forEach(radio => {
            questionNames.add(radio.name);
        });
        return questionNames.size;
    }
    
    updateQuestionNavigation() {
        document.querySelectorAll('.question-nav').forEach((btn, index) => {
            const questionNum = index + 1;
            const isAnswered = this.isQuestionAnswered(questionNum);
            
            btn.classList.remove('answered', 'btn-success', 'btn-outline-secondary');
            
            if (isAnswered) {
                btn.classList.add('answered', 'btn-success');
            } else {
                btn.classList.add('btn-outline-secondary');
            }
        });
    }
    
    isQuestionAnswered(questionNum) {
        const questionInputs = document.querySelectorAll(`input[name*="question_"]:checked`);
        // This is a simplified check - in real implementation, you'd need to match the specific question
        return questionInputs.length >= questionNum;
    }
}

// Utility functions
function scrollToElement(elementId, offset = 100) {
    const element = document.getElementById(elementId);
    if (element) {
        const elementPosition = element.offsetTop - offset;
        window.scrollTo({
            top: elementPosition,
            behavior: 'smooth'
        });
    }
}

function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
    notification.style.cssText = 'top: 20px; right: 20px; z-index: 1060; max-width: 350px;';
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(notification);
    
    // Auto-remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.parentNode.removeChild(notification);
        }
    }, 5000);
}

function formatTime(seconds) {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    return `${minutes.toString().padStart(2, '0')}:${remainingSeconds.toString().padStart(2, '0')}`;
}

function validateQuizForm() {
    const form = document.getElementById('quiz-form');
    if (!form) return true;
    
    let isValid = true;
    const errors = [];
    
    // Check if all questions are answered
    const questionNames = new Set();
    document.querySelectorAll('input[type="radio"]').forEach(radio => {
        questionNames.add(radio.name);
    });
    
    const answeredQuestions = new Set();
    document.querySelectorAll('input[type="radio"]:checked').forEach(radio => {
        answeredQuestions.add(radio.name);
    });
    
    if (answeredQuestions.size < questionNames.size) {
        errors.push('Пожалуйста, ответьте на все вопросы');
        isValid = false;
    }
    
    // Show errors if any
    if (errors.length > 0) {
        errors.forEach(error => {
            showNotification(error, 'danger');
        });
    }
    
    return isValid;
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltips = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltips.forEach(tooltip => {
        new bootstrap.Tooltip(tooltip);
    });
    
    // Initialize popovers
    const popovers = document.querySelectorAll('[data-bs-toggle="popover"]');
    popovers.forEach(popover => {
        new bootstrap.Popover(popover);
    });
    
    // Form validation
    const forms = document.querySelectorAll('.needs-validation');
    forms.forEach(form => {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });
    
    // Auto-save form data (for quiz creation)
    const createQuizForm = document.getElementById('quiz-form');
    if (createQuizForm) {
        setInterval(() => {
            const formData = new FormData(createQuizForm);
            const data = Object.fromEntries(formData.entries());
            localStorage.setItem('quiz-draft', JSON.stringify(data));
        }, 30000); // Save every 30 seconds
    }
    
    // Restore form data on page load
    const draftData = localStorage.getItem('quiz-draft');
    if (draftData && createQuizForm) {
        try {
            const data = JSON.parse(draftData);
            Object.keys(data).forEach(key => {
                const input = createQuizForm.querySelector(`[name="${key}"]`);
                if (input) {
                    input.value = data[key];
                }
            });
        } catch (e) {
            console.log('Could not restore draft:', e);
        }
    }
    
    // Clear draft on successful submission
    const successMessage = document.querySelector('.alert-success');
    if (successMessage) {
        localStorage.removeItem('quiz-draft');
    }
    
    // Smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Enhanced mobile menu behavior
    const navbarToggler = document.querySelector('.navbar-toggler');
    const navbarCollapse = document.querySelector('.navbar-collapse');
    
    if (navbarToggler && navbarCollapse) {
        // Close menu when clicking outside
        document.addEventListener('click', function(e) {
            if (!navbarToggler.contains(e.target) && !navbarCollapse.contains(e.target)) {
                if (navbarCollapse.classList.contains('show')) {
                    navbarToggler.click();
                }
            }
        });
        
        // Close menu when clicking on a link
        navbarCollapse.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', () => {
                if (navbarCollapse.classList.contains('show')) {
                    navbarToggler.click();
                }
            });
        });
    }
});

// Prevent accidental navigation away from quiz
function preventNavigationDuringQuiz() {
    let quizInProgress = document.querySelector('.quiz-form, #quiz-form');
    
    if (quizInProgress) {
        window.addEventListener('beforeunload', function(e) {
            e.preventDefault();
            e.returnValue = 'Вы уверены, что хотите покинуть страницу? Ваш прогресс будет потерян.';
        });
    }
}

// Call prevention function
preventNavigationDuringQuiz();

// Export functions for global use
window.QuizTimer = QuizTimer;
window.QuizProgressTracker = QuizProgressTracker;
window.showNotification = showNotification;
window.formatTime = formatTime;
window.validateQuizForm = validateQuizForm;
