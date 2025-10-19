from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, IntegerField, BooleanField, FieldList, FormField, SelectField
from wtforms.validators import DataRequired, Length, Email, EqualTo, NumberRange
from wtforms.widgets import TextArea

class LoginForm(FlaskForm):
    username = StringField('Имя пользователя', validators=[DataRequired(), Length(min=4, max=20)])
    password = PasswordField('Пароль', validators=[DataRequired()])

class RegisterForm(FlaskForm):
    username = StringField('Имя пользователя', validators=[DataRequired(), Length(min=4, max=20)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Пароль', validators=[DataRequired(), Length(min=6)])
    password2 = PasswordField('Повторите пароль', validators=[DataRequired(), EqualTo('password')])

class AnswerForm(FlaskForm):
    answer_text = StringField('Ответ', validators=[DataRequired(), Length(max=500)])
    is_correct = BooleanField('Правильный ответ')

class QuestionForm(FlaskForm):
    question_text = TextAreaField('Вопрос', validators=[DataRequired(), Length(max=1000)], widget=TextArea())
    question_type = SelectField('Тип вопроса', choices=[('multiple_choice', 'Множественный выбор'), ('true_false', 'Верно/Неверно')], default='multiple_choice')
    points = IntegerField('Баллы', validators=[DataRequired(), NumberRange(min=1, max=10)], default=1)
    answers = FieldList(FormField(AnswerForm), min_entries=2, max_entries=6)

class QuizForm(FlaskForm):
    title = StringField('Название квиза', validators=[DataRequired(), Length(max=200)])
    description = TextAreaField('Описание', validators=[Length(max=1000)], widget=TextArea())
    time_limit = IntegerField('Время на прохождение (минуты)', validators=[DataRequired(), NumberRange(min=1, max=180)], default=10)
    questions = FieldList(FormField(QuestionForm), min_entries=1)
