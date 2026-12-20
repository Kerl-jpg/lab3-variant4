import os
import io
import base64
import uuid
import secrets
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.utils import secure_filename
from PIL import Image
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from forms import MixForm

app = Flask(__name__)
app.config['SECRET_KEY'] = 'tusur-lab3-secret-key'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif'}

def plot_color_distribution(image_source, title):
    """Строит график распределения RGB-каналов и возвращает base64-строку PNG."""
    if isinstance(image_source, str):
        img = Image.open(image_source).convert('RGB')
    else:
        img = image_source.convert('RGB')

    arr = np.array(img)
    colors = ('r', 'g', 'b')
    plt.figure(figsize=(6, 4))
    for i, color in enumerate(colors):
        hist, bins = np.histogram(arr[:, :, i], bins=256, range=(0, 256))
        plt.plot(bins[:-1], hist, color=color, alpha=0.7, label=f'{color.upper()} channel')
    plt.title(title)
    plt.xlabel('Интенсивность пикселя')
    plt.ylabel('Частота')
    plt.legend()
    plt.tight_layout()
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)
    plt.close()
    return base64.b64encode(buf.getvalue()).decode('utf-8')

def apply_channel_order(img, order):
    """
    Переставляет каналы RGB-изображения согласно строке order,
    например 'bgr', 'brg', 'grb', 'gbr', 'rbg', 'rgb'.
    Возвращает новое PIL-изображение.
    """
    arr = np.array(img.convert('RGB'))
    index_map = {'r': 0, 'g': 1, 'b': 2}
    idx = [index_map[c] for c in order.lower()]
    reordered = arr[:, :, idx]
    return Image.fromarray(reordered, mode='RGB')

@app.route('/', methods=['GET', 'POST'])
def index():
    form = MixForm()
    if request.method == 'GET':
        session['cap_nonce'] = secrets.token_urlsafe(16)
    if request.method == 'POST':
        print("DEBUG validate:", form.validate_on_submit())
        print("DEBUG errors:", form.errors)
        print("DEBUG cap_token:", repr(request.form.get('cap_token')))
        print("DEBUG cap_nonce form:", repr(request.form.get('cap_nonce')))
        print("DEBUG cap_nonce session:", repr(session.get('cap_nonce')))
    if form.validate_on_submit():
        # Проверка капчи: токен + одноразовый nonce
        if (request.form.get('cap_token') != 'ok'
               or not session.get('cap_nonce')
               or request.form.get('cap_nonce') != session['cap_nonce']):
            flash('Пройдите испытание «Змейка 5×5».', 'error')
            return render_template('index.html', form=form,
                           cap_nonce=session.get('cap_nonce', ''))
        session.pop('cap_nonce', None)  # nonce одноразовый

        file1 = form.image1.data
        file2 = form.image2.data
        if not (allowed_file(file1.filename) and allowed_file(file2.filename)):
            flash('Разрешены только PNG, JPG, JPEG, GIF.', 'error')
            return render_template('index.html', form=form,
                       cap_nonce=session.get('cap_nonce', ''))

        filename1 = secure_filename(file1.filename)
        filename2 = secure_filename(file2.filename)
        # Уникальные имена, чтобы не перезаписывать
        uid = uuid.uuid4().hex[:8]
        filename1 = f"{uid}_{filename1}"
        filename2 = f"{uid}_{filename2}"
        path1 = os.path.join(app.config['UPLOAD_FOLDER'], filename1)
        path2 = os.path.join(app.config['UPLOAD_FOLDER'], filename2)
        file1.save(path1)
        file2.save(path2)

        alpha = float(form.alpha.data)
        order1 = form.channel_order1.data
        order2 = form.channel_order2.data

        img1 = Image.open(path1).convert('RGB')
        img2 = Image.open(path2).convert('RGB')
        # Приводим к одному размеру (по первому изображению)
        img2 = img2.resize(img1.size)

        img1 = apply_channel_order(img1, order1)
        img2 = apply_channel_order(img2, order2)

        blended = Image.blend(img1, img2, alpha)

        # Вместо сохранения в файл, конвертируем в base64
        buffered = io.BytesIO()
        blended.save(buffered, format="PNG")
        blended_base64 = base64.b64encode(buffered.getvalue()).decode('utf-8')

        # Графики
        plot1 = plot_color_distribution(path1, f'Исходное 1: {filename1} (порядок {order1.upper()})')
        plot2 = plot_color_distribution(path2, f'Исходное 2: {filename2} (порядок {order2.upper()})')
        plot_blended = plot_color_distribution(blended, f'Смешанное (alpha={alpha})')

        return render_template('result.html',
                               blended_image=blended_base64,
                               plot1=plot1, plot2=plot2, plot_blended=plot_blended,
                               alpha=alpha,
                               order1=order1.upper(), order2=order2.upper())
    return render_template('index.html', form=form,
                           cap_nonce=session.get('cap_nonce', ''))

if __name__ == '__main__':
    app.run(debug=True)
