from flask import render_template, redirect, url_for, flash, request, session, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from urllib.parse import urlparse
from app import app, db
from models import User, Quiz, Question, Answer, QuizAttempt, UserResponse
from forms import LoginForm, RegisterForm, QuizForm, QuestionForm, AnswerForm
import json
from datetime import datetime


@app.route('/api/data')
def get_data():
    data = {"items": [1, 2, 3]}
    headers = {"Content-Type": "application/json"}
    return jsonify(data), 200, headers


@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    # Show latest quizzes for non-authenticated users
    latest_quizzes = Quiz.query.filter_by(is_active=True).order_by(Quiz.created_at.desc()).limit(6).all()
    return render_template('index.html', quizzes=latest_quizzes)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and user.check_password(form.password.data):
            login_user(user)
            next_page = request.args.get('next')
            if not next_page or urlparse(next_page).netloc != '':
                next_page = url_for('dashboard')
            flash('Добро пожаловать!', 'success')
            return redirect(next_page)
        flash('Неверное имя пользователя или пароль', 'danger')

    return render_template('login.html', form=form)


@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    form = RegisterForm()
    if form.validate_on_submit():
        # Check if username or email already exists
        existing_user = User.query.filter(
            (User.username == form.username.data) | (User.email == form.email.data)
        ).first()

        if existing_user:
            if existing_user.username == form.username.data:
                flash('Имя пользователя уже занято', 'danger')
            else:
                flash('Email уже зарегистрирован', 'danger')
            return render_template('register.html', form=form)

        user = User(username=form.username.data, email=form.email.data)
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()

        flash('Регистрация успешна! Теперь вы можете войти в систему.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    # User's recent quiz attempts
    recent_attempts = QuizAttempt.query.filter_by(user_id=current_user.id).order_by(
        QuizAttempt.completed_at.desc()).limit(5).all()

    # User's created quizzes
    created_quizzes = Quiz.query.filter_by(creator_id=current_user.id).order_by(Quiz.created_at.desc()).limit(5).all()

    # Available quizzes to take
    available_quizzes = Quiz.query.filter_by(is_active=True).order_by(Quiz.created_at.desc()).limit(6).all()

    return render_template('dashboard.html',
                           recent_attempts=recent_attempts,
                           created_quizzes=created_quizzes,
                           available_quizzes=available_quizzes)


@app.route('/quizzes')
def quiz_list():
    page = request.args.get('page', 1, type=int)
    quizzes = Quiz.query.filter_by(is_active=True).order_by(Quiz.created_at.desc()).paginate(
        page=page, per_page=12, error_out=False
    )
    return render_template('quiz_list.html', quizzes=quizzes)


@app.route('/quiz/<int:quiz_id>')
def quiz_detail(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)

    # Get user's best attempt if logged in
    best_attempt = None
    if current_user.is_authenticated:
        best_attempt = QuizAttempt.query.filter_by(
            user_id=current_user.id, quiz_id=quiz_id
        ).order_by(QuizAttempt.score.desc()).first()

    return render_template('quiz_detail.html', quiz=quiz, best_attempt=best_attempt)


@app.route('/take_quiz/<int:quiz_id>')
@login_required
def take_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    if not quiz.is_active:
        flash('Этот квиз недоступен', 'warning')
        return redirect(url_for('quiz_list'))

    # Store quiz start time in session
    session['quiz_start_time'] = datetime.utcnow().timestamp()
    session['quiz_id'] = quiz_id

    return render_template('take_quiz.html', quiz=quiz)


@app.route('/submit_quiz/<int:quiz_id>', methods=['POST'])
@login_required
def submit_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)

    # Check if this is the same quiz session
    if session.get('quiz_id') != quiz_id:
        flash('Недействительная сессия квиза', 'danger')
        return redirect(url_for('quiz_detail', quiz_id=quiz_id))

    # Calculate time taken
    start_time = session.get('quiz_start_time')
    if start_time:
        time_taken = int(datetime.utcnow().timestamp() - start_time)
        # Check if time limit exceeded
        if time_taken > quiz.time_limit:
            flash('Время на прохождение квиза истекло', 'warning')
    else:
        time_taken = quiz.time_limit

    # Create quiz attempt
    attempt = QuizAttempt(
        user_id=current_user.id,
        quiz_id=quiz_id,
        time_taken=time_taken,
        max_score=quiz.get_max_score()
    )

    total_score = 0

    # Process answers
    for question in quiz.questions:
        answer_id = request.form.get(f'question_{question.id}')
        if answer_id:
            selected_answer = Answer.query.get(int(answer_id))
            if selected_answer and selected_answer.question_id == question.id:
                points_earned = question.points if selected_answer.is_correct else 0
                total_score += points_earned

                response = UserResponse(
                    question_id=question.id,
                    selected_answer_id=selected_answer.id,
                    is_correct=selected_answer.is_correct,
                    points_earned=points_earned
                )
                attempt.responses.append(response)

    attempt.score = total_score
    db.session.add(attempt)

    # Update user's total score and quiz count
    current_user.total_score += total_score
    current_user.quizzes_taken += 1

    db.session.commit()

    # Clear session
    session.pop('quiz_start_time', None)
    session.pop('quiz_id', None)

    flash(f'Квиз завершен! Ваш результат: {total_score} из {quiz.get_max_score()} баллов', 'success')
    return redirect(url_for('index'))


@app.route('/quiz_result/<int:attempt_id>')
@login_required
def quiz_result(attempt_id):
    attempt = QuizAttempt.query.get_or_404(attempt_id)

    # Check if user owns this attempt
    if attempt.user_id != current_user.id:
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('dashboard'))

    return render_template('quiz_result.html', attempt=attempt)


@app.route('/leaderboard')
def leaderboard():
    # Top users by total score
    top_users = User.query.filter(User.total_score > 0).order_by(User.total_score.desc()).limit(50).all()

    # Recent high scores
    recent_attempts = QuizAttempt.query.join(User).order_by(QuizAttempt.completed_at.desc()).limit(10).all()

    return render_template('leaderboard.html', top_users=top_users, recent_attempts=recent_attempts)


@app.route('/delete_quiz/<int:quiz_id>', methods=['POST'])
@login_required
def delete_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)

    # Check if current user is the creator
    if quiz.creator_id != current_user.id:
        flash('У вас нет прав для удаления этого квиза', 'danger')
        return redirect(url_for('quiz_detail', quiz_id=quiz_id))

    # Store quiz title for flash message
    quiz_title = quiz.title

    try:
        # Delete the quiz (cascade will handle related data)
        db.session.delete(quiz)
        db.session.commit()
        flash(f'Квиз "{quiz_title}" успешно удален', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Ошибка при удалении квиза', 'danger')

    return redirect(url_for('dashboard'))


@app.route('/create_quiz', methods=['GET', 'POST'])
@login_required
def create_quiz():
    if request.method == 'POST':
        title = request.form.get('title')
        description = request.form.get('description', '')
        time_limit = int(request.form.get('time_limit', 10)) * 60  # Convert to seconds

        if not title:
            flash('Название квиза обязательно', 'danger')
            return render_template('create_quiz.html')

        # Create quiz
        quiz = Quiz(
            title=title,
            description=description,
            time_limit=time_limit,
            creator_id=current_user.id
        )
        db.session.add(quiz)
        db.session.flush()  # Get quiz ID

        # Process questions
        question_count = int(request.form.get('question_count', 0))
        if question_count == 0:
            flash('Добавьте хотя бы один вопрос', 'danger')
            db.session.rollback()
            return render_template('create_quiz.html')

        for i in range(question_count):
            question_text = request.form.get(f'question_{i}')
            question_type = request.form.get(f'question_type_{i}', 'multiple_choice')
            points = int(request.form.get(f'points_{i}', 1))

            if not question_text:
                continue

            question = Question(
                quiz_id=quiz.id,
                question_text=question_text,
                question_type=question_type,
                points=points,
                order_num=i
            )
            db.session.add(question)
            db.session.flush()  # Get question ID

            # Process answers
            answer_count = int(request.form.get(f'answer_count_{i}', 0))
            correct_answers = 0

            for j in range(answer_count):
                answer_text = request.form.get(f'answer_{i}_{j}')
                is_correct = request.form.get(f'correct_{i}_{j}') == 'on'

                if not answer_text:
                    continue

                if is_correct:
                    correct_answers += 1

                answer = Answer(
                    question_id=question.id,
                    answer_text=answer_text,
                    is_correct=is_correct,
                    order_num=j
                )
                db.session.add(answer)

            # Validate that at least one answer is correct
            if correct_answers == 0:
                flash(f'Вопрос {i + 1} должен иметь хотя бы один правильный ответ', 'danger')
                db.session.rollback()
                return render_template('create_quiz.html')

        db.session.commit()
        flash('Квиз успешно создан!', 'success')
        return redirect(url_for('quiz_detail', quiz_id=quiz.id))

    return render_template('create_quiz.html')


@app.route('/api/quiz_timer/<int:quiz_id>')
@login_required
def quiz_timer(quiz_id):
    """API endpoint to check remaining time for quiz"""
    start_time = session.get('quiz_start_time')
    quiz = Quiz.query.get_or_404(quiz_id)

    if not start_time or session.get('quiz_id') != quiz_id:
        return jsonify({'error': 'Invalid quiz session'}), 400

    elapsed = int(datetime.utcnow().timestamp() - start_time)
    remaining = max(0, quiz.time_limit - elapsed)

    return jsonify({
        'remaining': remaining,
        'elapsed': elapsed,
        'time_limit': quiz.time_limit
    })


@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500
