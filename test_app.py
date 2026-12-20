import io
import unittest
from PIL import Image
from app import app


def make_image_bytes(color=(255, 0, 0), size=(10, 10)):
    buf = io.BytesIO()
    Image.new('RGB', size, color).save(buf, format='PNG')
    buf.seek(0)
    return buf


class AppTestCase(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True, WTF_CSRF_ENABLED=False)
        self.client = app.test_client()

    def test_index_page(self):
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'<form', r.data)             

    def test_blend_success(self):
        data = {
            'image1': (make_image_bytes((255, 0, 0)), 'a.png'),
            'image2': (make_image_bytes((0, 0, 255)), 'b.png'),
            'alpha': '0.5',
            'captcha': 'TUSUR',
        }
        r = self.client.post('/', data=data, content_type='multipart/form-data')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'data:image/png;base64,', r.data)  # картинка отрисована

    def test_wrong_captcha(self):
        data = {
            'image1': (make_image_bytes(), 'a.png'),
            'image2': (make_image_bytes(), 'b.png'),
            'alpha': '0.5',
            'captcha': 'WRONG',
        }
        r = self.client.post('/', data=data, content_type='multipart/form-data')
        self.assertIn('Неверное слово-капча'.encode('utf-8'), r.data)


if __name__ == '__main__':
    unittest.main()
