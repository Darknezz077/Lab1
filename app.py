"""
Веб-приложение Flask для рисования креста на изображении.
"""
import os
import uuid
import numpy as np
from flask import Flask, render_template, request, send_file
from PIL import Image, ImageDraw
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from io import BytesIO
import base64
from flask_wtf import FlaskForm, RecaptchaField
from wtforms import SubmitField
from flask_wtf.file import FileField, FileAllowed, FileRequired

app = Flask(__name__)

# Конфигурация для reCAPTCHA
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
app.config['RECAPTCHA_PUBLIC_KEY'] = os.environ.get('RECAPTCHA_PUBLIC_KEY')
app.config['RECAPTCHA_PRIVATE_KEY'] = os.environ.get('RECAPTCHA_PRIVATE_KEY')
app.config['RECAPTCHA_USE_SSL'] = False
app.config['RECAPTCHA_OPTIONS'] = {'theme': 'light'}

app.config['UPLOAD_FOLDER'] = 'static/uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


# Форма с капчей Google
class ImageForm(FlaskForm):
    """Форма для загрузки изображения с Google reCAPTCHA."""
    image = FileField('Изображение', validators=[
        FileRequired(),
        FileAllowed(['jpg', 'jpeg', 'png'], 'Только изображения!')
    ])
    recaptcha = RecaptchaField()
    submit = SubmitField('Нарисовать крест')


def draw_cross(image, direction, color_hex, thickness):
    """Рисует крест на изображении."""
    draw = ImageDraw.Draw(image)
    width, height = image.size

    # HEX в RGB
    color_rgb = tuple(int(color_hex[i:i+2], 16) for i in (1, 3, 5))

    if direction == 'vertical':
        # Вертикальный крест
        x_center = width // 2
        draw.line([(x_center, 0), (x_center, height)],
                  fill=color_rgb, width=thickness)
        y_center = height // 2
        quarter_width = width // 4
        draw.line([(x_center - quarter_width, y_center),
                   (x_center + quarter_width, y_center)],
                  fill=color_rgb, width=thickness)

    else:  # horizontal
        # Горизонтальный крест
        y_center = height // 2
        draw.line([(0, y_center), (width, y_center)],
                  fill=color_rgb, width=thickness)
        x_center = width // 2
        quarter_height = height // 4
        draw.line([(x_center, y_center - quarter_height),
                   (x_center, y_center + quarter_height)],
                  fill=color_rgb, width=thickness)

    return image


def create_color_distribution_plot(img, title):
    """Создает график распределения цветов."""
    img_array = np.array(img)

    plt.figure(figsize=(10, 8))

    # R канал
    plt.subplot(2, 2, 1)
    plt.hist(img_array[:,:,0].flatten(), bins=50, color='red', alpha=0.7)
    plt.title('Красный канал (R)')
    plt.xlabel('Интенсивность')
    plt.ylabel('Частота')

    # G канал
    plt.subplot(2, 2, 2)
    plt.hist(img_array[:,:,1].flatten(), bins=50, color='green', alpha=0.7)
    plt.title('Зеленый канал (G)')
    plt.xlabel('Интенсивность')
    plt.ylabel('Частота')

    # B канал
    plt.subplot(2, 2, 3)
    plt.hist(img_array[:,:,2].flatten(), bins=50, color='blue', alpha=0.7)
    plt.title('Синий канал (B)')
    plt.xlabel('Интенсивность')
    plt.ylabel('Частота')

    # Общая гистограмма
    plt.subplot(2, 2, 4)
    colors = ['red', 'green', 'blue']
    for i in range(3):
        plt.hist(img_array[:,:,i].flatten(), bins=50,
                color=colors[i], alpha=0.5, label=['R','G','B'][i])
    plt.title('Все каналы')
    plt.xlabel('Интенсивность')
    plt.ylabel('Частота')
    plt.legend()

    plt.suptitle(title, fontsize=14)
    plt.tight_layout()

    # Сохраняем график в base64
    buf = BytesIO()
    plt.savefig(buf, format='png', dpi=100)
    plt.close()
    buf.seek(0)
    plot_data = base64.b64encode(buf.read()).decode('utf-8')
    return plot_data


@app.route('/', methods=['GET', 'POST'])
def index():
    """Главная страница."""
    form = ImageForm()
    result_data = None

    if form.validate_on_submit():
        # Получаем файл из формы
        file = form.image.data

        # Получаем параметры из формы
        direction = request.form.get('direction', 'vertical')
        color_hex = request.form.get('color', '#FF5733')
        thickness = int(request.form.get('thickness', 3))
        thickness = max(1, min(10, thickness))

        # Открываем и обрабатываем изображение
        original_img = Image.open(file.stream).convert('RGB')

        # Рисуем крест на копии
        result_img = draw_cross(original_img.copy(), direction, color_hex, thickness)

        # Сохраняем результат
        result_filename = f'result_{uuid.uuid4().hex}.png'
        result_path = os.path.join(app.config['UPLOAD_FOLDER'], result_filename)
        result_img.save(result_path)

        # Создаем графики распределения цветов
        original_plot = create_color_distribution_plot(original_img, 'Исходное изображение')
        result_plot = create_color_distribution_plot(result_img, 'Изображение с крестом')

        # Информация о типе креста
        cross_info = ""
        if direction == 'vertical':
            cross_info = "Вертикальный крест: полная вертикальная линия + горизонтальная линия длиной 1/4 ширины"
        else:
            cross_info = "Горизонтальный крест: полная горизонтальная линия + вертикальная линия длиной 1/4 высоты"

        result_data = {
            'image': result_filename,
            'color_hex': color_hex,
            'thickness': thickness,
            'direction': direction,
            'original_plot': original_plot,
            'result_plot': result_plot,
            'cross_info': cross_info
        }

    return render_template('index.html', form=form, result_data=result_data)


@app.route('/image/<filename>')
def get_image(filename):
    """Отображение изображения."""
    path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    return send_file(path)


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)