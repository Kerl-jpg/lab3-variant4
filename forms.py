from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import DecimalField, StringField, SubmitField
from wtforms.validators import DataRequired, NumberRange

class MixForm(FlaskForm):
    image1 = FileField('Первое изображение', validators=[
        FileRequired(), FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Только изображения!')
    ])
    image2 = FileField('Второе изображение', validators=[
        FileRequired(), FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Только изображения!')
    ])
    alpha = DecimalField('Коэффициент смешения (0.0 – 1.0)', default=0.5, validators=[
        DataRequired(), NumberRange(min=0.0, max=1.0, message='Введите число от 0 до 1')
    ])
    captcha = StringField('Введите слово TUSUR', validators=[DataRequired()])
    submit = SubmitField('Смешать')
