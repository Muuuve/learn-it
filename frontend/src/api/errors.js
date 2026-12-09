const ERROR_MAP = {
  'Teacher not found': 'Преподаватель не найден',
  'Course not found': 'Курс не найден',
  'Only published courses can be featured on home': 'На главную можно добавить только опубликованный курс',
  'Owned courses cannot be added to favorites': 'Купленные курсы нельзя добавить в избранное',
  'Favorite not found': 'Курс не найден в избранном',
  'Not authenticated': 'Требуется авторизация',
  'Invalid token': 'Недействительный токен',
  'User not found': 'Пользователь не найден',
  'Admin only': 'Доступ только для администратора',
  'Login already taken': 'Этот логин уже занят',
  'Invalid credentials': 'Неверный логин или пароль',
  'User is inactive': 'Пользователь деактивирован',
  'Old password is incorrect': 'Неверный текущий пароль',
  'Already enrolled': 'Вы уже записаны на этот курс',
  'Already in cart': 'Курс уже в корзине',
  'Cart item not found': 'Товар не найден в корзине',
  'Cart is empty': 'Корзина пуста',
  'Order not found': 'Заказ не найден',
  'Order cannot be paid': 'Этот заказ нельзя оплатить',
  'File too large': 'Файл слишком большой',
  'Unsupported file type': 'Неподдерживаемый тип файла',
  'Invalid path': 'Некорректный путь к файлу',
  'File not found': 'Файл не найден',
  'Password too short': 'Пароль слишком короткий',
  'Cannot block your own account': 'Нельзя заблокировать свой аккаунт',
  'Review not found': 'Отзыв не найден',
  'Отзыв уже оставлен': 'Отзыв уже оставлен',
  'Category not found': 'Категория не найдена',
  'Module not found': 'Модуль не найден',
  'Lesson not found': 'Урок не найден',
  'File required for this material type': 'Для этого типа материала нужен файл',
  'Content required for this material type': 'Для этого типа материала нужно содержимое',
  'Material not found': 'Материал не найден',
  'Login must not contain spaces': 'Логин не должен содержать пробелы',
  'New passwords do not match': 'Новые пароли не совпадают',
  'Value error, Login must not contain spaces': 'Логин не должен содержать пробелы',
  'Value error, New passwords do not match': 'Новые пароли не совпадают',
  'Request failed': 'Запрос не выполнен',
  'Not Found': 'Не найдено',
  'Unauthorized': 'Требуется авторизация',
  'Forbidden': 'Доступ запрещён',
  'Bad Request': 'Некорректный запрос',
  'Conflict': 'Конфликт данных',
  'Unprocessable Entity': 'Ошибка проверки данных',
  'Internal Server Error': 'Внутренняя ошибка сервера',
}

const FIELD_NAMES = {
  login: 'логин',
  password: 'пароль',
  old_password: 'текущий пароль',
  new_password: 'новый пароль',
  new_password_confirm: 'подтверждение пароля',
  first_name: 'имя',
  last_name: 'фамилия',
  title: 'название',
  description: 'описание',
  name: 'имя',
  text: 'текст',
  rating: 'оценка',
  course_id: 'курс',
  answers: 'ответы',
  content: 'содержимое',
  body: '',
  query: '',
  path: '',
  header: '',
}

function pluralSymbols(count) {
  const n = Math.abs(Number(count)) % 100
  const n1 = n % 10
  if (n >= 11 && n <= 19) return 'символов'
  if (n1 === 1) return 'символ'
  if (n1 >= 2 && n1 <= 4) return 'символа'
  return 'символов'
}

function fieldLabel(loc = []) {
  const meaningful = loc.map(String).filter((part) => !['body', 'query', 'path', 'header'].includes(part))
  if (!meaningful.length) return 'поле'
  const key = meaningful[meaningful.length - 1]
  return FIELD_NAMES[key] || key
}

function translateValidationMsg(msg = '', ctx = {}) {
  const mapped = ERROR_MAP[msg] || ERROR_MAP[msg.replace(/^Value error, /, '')]
  if (mapped) return mapped

  if (msg === 'Field required' || msg === 'field required') return 'Обязательное поле'
  if (msg.includes('String should have at least')) {
    const min = ctx.min_length
    return min != null
      ? `Минимальная длина — ${min} ${pluralSymbols(min)}`
      : 'Слишком короткое значение'
  }
  if (msg.includes('String should have at most')) {
    const max = ctx.max_length
    return max != null
      ? `Максимальная длина — ${max} ${pluralSymbols(max)}`
      : 'Слишком длинное значение'
  }
  if (msg.includes('should be greater than or equal to')) {
    return ctx.ge != null ? `Значение должно быть не меньше ${ctx.ge}` : 'Значение слишком маленькое'
  }
  if (msg.includes('should be less than or equal to')) {
    return ctx.le != null ? `Значение должно быть не больше ${ctx.le}` : 'Значение слишком большое'
  }
  if (msg.startsWith('Input should be a valid integer')) return 'Ожидается целое число'
  if (msg.startsWith('Input should be a valid number')) return 'Ожидается число'
  if (msg.startsWith('Input should be a valid string')) return 'Ожидается строка'
  if (msg.startsWith('Input should be a valid boolean')) return 'Ожидается логическое значение'
  if (msg.startsWith('Value error, ')) return translateErrorMessage(msg.slice('Value error, '.length))

  return msg
}

export function translateErrorMessage(message) {
  if (!message) return 'Запрос не выполнен'
  if (typeof message !== 'string') return String(message)
  if (ERROR_MAP[message]) return ERROR_MAP[message]
  if (/[А-Яа-яЁё]/.test(message)) return message
  return message
}

export function translateApiDetail(detail, fallback = 'Запрос не выполнен') {
  if (detail == null || detail === '') return fallback

  if (typeof detail === 'string') {
    return translateErrorMessage(detail)
  }

  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (typeof item === 'string') return translateErrorMessage(item)
        const label = fieldLabel(item.loc || [])
        const msg = translateValidationMsg(item.msg || '', item.ctx || {})
        return `${label}: ${msg}`
      })
      .join('; ')
  }

  if (typeof detail === 'object' && detail.msg) {
    return translateValidationMsg(detail.msg, detail.ctx || {})
  }

  return fallback
}
