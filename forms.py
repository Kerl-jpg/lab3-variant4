from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from wtforms import DecimalField, SelectField, SubmitField, HiddenField
from wtforms.validators import DataRequired, NumberRange
from wtforms import SelectField
from wtforms.fields.choices import SelectChoice

CHANNEL_CHOICES = [
    SelectChoice('rgb', 'RGB'),
    SelectChoice('bgr', 'BGR'),
    SelectChoice('brg', 'BRG'),
    SelectChoice('grb', 'GRB'),
    SelectChoice('gbr', 'GBR'),
    SelectChoice('rbg', 'RBG'),
]

class MixForm(FlaskForm):
    image1 = FileField('Первое изображение', validators=[
        FileRequired(), FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Только изображения!')
    ])
    channel_order1 = SelectField('Порядок каналов для первого изображения',
                                 choices=CHANNEL_CHOICES, default='rgb',
                                 validators=[DataRequired()])
    image2 = FileField('Второе изображение', validators=[
        FileRequired(), FileAllowed(['jpg', 'jpeg', 'png', 'gif'], 'Только изображения!')
    ])
    channel_order2 = SelectField('Порядок каналов для второго изображения',
                                 choices=CHANNEL_CHOICES, default='rgb',
                                 validators=[DataRequired()])
    alpha = DecimalField('Коэффициент смешения (0.0 – 1.0)', default=0.5, validators=[
        DataRequired(), NumberRange(min=0.0, max=1.0, message='Введите число от 0 до 1')
    ])
    submit = SubmitField('Смешать')