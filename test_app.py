import io
import unittest
from PIL import Image
from app import app


def make_image_bytes(color=(255, 0, 0), size=(10, 10)):
    """Создаёт PNG-изображение заданного цвета и возвращает BytesIO."""
    buf = io.BytesIO()
    Image.new('RGB', size, color).save(buf, format='PNG')
    buf.seek(0)
    return buf


class AppTestCase(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
        self.client = app.test_client()

    # ------------------------------------------------------------------
    # Вспомогательный метод: получает nonce с главной страницы (GET)
    # и возвращает его значение из сессии через повторный GET.
    # ------------------------------------------------------------------
    def _get_nonce(self):
        """Делает GET / и возвращает cap_nonce из сессии (через cookie)."""
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        # Nonce лежит в сессии; прочитать его напрямую из cookie нельзя
        # (подписан), поэтому берём из HTML-формы.
        html = r.data.decode('utf-8')
        # Ищем value="..." в input name="cap_nonce"
        marker = 'name="cap_nonce"'
        idx = html.find(marker)
        self.assertNotEqual(idx, -1, 'Поле cap_nonce не найдено в форме')
        # value может быть на той же строке или на следующей
        snippet = html[idx:idx + 200]
        v_idx = snippet.find('value="')
        self.assertNotEqual(v_idx, -1, 'У cap_nonce нет value')
        start = v_idx + len('value="')
        end = snippet.find('"', start)
        return snippet[start:end]

    # ------------------------------------------------------------------
    # 1. Главная страница
    # ------------------------------------------------------------------
    def test_index_page(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'<form', r.data)
        self.assertIn(b'id="snake"', r.data)          # canvas змейки
        self.assertIn(b'name="cap_nonce"', r.data)    # скрытое поле nonce
        self.assertIn(b'name="channel_order1"', r.data)
        self.assertIn(b'name="channel_order2"', r.data)

    # ------------------------------------------------------------------
    # 2. Успешное смешивание: капча пройдена, nonce совпадает
    # ------------------------------------------------------------------
    def test_blend_success(self):
        nonce = self._get_nonce()
        data = {
            'image1': (make_image_bytes((255, 0, 0)), 'a.png'),
            'image2': (make_image_bytes((0, 0, 255)), 'b.png'),
            'channel_order1': 'rgb',
            'channel_order2': 'rgb',
            'alpha': '0.5',
            'cap_token': 'ok',
            'cap_nonce': nonce,
        }
        r = self.client.post('/', data=data, content_type='multipart/form-data')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'data:image/png;base64,', r.data)   # смешанное изображение
        self.assertIn('Результат'.encode('utf-8'), r.data) # заголовок result.html

    # ------------------------------------------------------------------
    # 3. Неверный токен капчи (змейка не пройдена)
    # ------------------------------------------------------------------
    def test_wrong_cap_token(self):
        nonce = self._get_nonce()
        data = {
            'image1': (make_image_bytes(), 'a.png'),
            'image2': (make_image_bytes(), 'b.png'),
            'channel_order1': 'rgb',
            'channel_order2': 'rgb',
            'alpha': '0.5',
            'cap_token': '',          # пустой — змейка не пройдена
            'cap_nonce': nonce,
        }
        r = self.client.post('/', data=data, content_type='multipart/form-data')
        self.assertIn('Пройдите испытание'.encode('utf-8'), r.data)
        self.assertNotIn(b'data:image/png;base64,', r.data)  # результата нет

    # ------------------------------------------------------------------
    # 4. Неверный nonce (подделка / повтор)
    # ------------------------------------------------------------------
    def test_wrong_nonce(self):
        self._get_nonce()  # получаем сессию с nonce
        data = {
            'image1': (make_image_bytes(), 'a.png'),
            'image2': (make_image_bytes(), 'b.png'),
            'channel_order1': 'rgb',
            'channel_order2': 'rgb',
            'alpha': '0.5',
            'cap_token': 'ok',
            'cap_nonce': 'WRONG_NONCE',   # не совпадает с сессией
        }
        r = self.client.post('/', data=data, content_type='multipart/form-data')
        self.assertIn('Пройдите испытание'.encode('utf-8'), r.data)

    # ------------------------------------------------------------------
    # 5. Разные порядки каналов дают разный результат
    # ------------------------------------------------------------------
    def test_channel_order_affects_result(self):
        # Первое смешивание: rgb + rgb
        nonce1 = self._get_nonce()
        data1 = {
            'image1': (make_image_bytes((255, 0, 0)), 'a.png'),
            'image2': (make_image_bytes((0, 255, 0)), 'b.png'),
            'channel_order1': 'rgb',
            'channel_order2': 'rgb',
            'alpha': '0.5',
            'cap_token': 'ok',
            'cap_nonce': nonce1,
        }
        r1 = self.client.post('/', data=data1, content_type='multipart/form-data')
        self.assertEqual(r1.status_code, 200)
        self.assertIn(b'data:image/png;base64,', r1.data)

        # Второе смешивание: bgr + bgr (красный и синий меняются местами)
        # Внимание: после успешного POST nonce удаляется из сессии,
        # поэтому нужен новый GET.
        self.client = app.test_client()  # чистим куки/сессию
        nonce2 = self._get_nonce()
        data2 = {
            'image1': (make_image_bytes((255, 0, 0)), 'a.png'),
            'image2': (make_image_bytes((0, 255, 0)), 'b.png'),
            'channel_order1': 'bgr',
            'channel_order2': 'bgr',
            'alpha': '0.5',
            'cap_token': 'ok',
            'cap_nonce': nonce2,
        }
        r2 = self.client.post('/', data=data2, content_type='multipart/form-data')
        self.assertEqual(r2.status_code, 200)
        self.assertIn(b'data:image/png;base64,', r2.data)

        # Результаты должны отличаться (разные base64)
        self.assertNotEqual(r1.data, r2.data)


if __name__ == '__main__':
    unittest.main()
