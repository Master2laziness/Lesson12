import requests
import json
from collections import Counter
import statistics
from typing import Dict, List, Any, Optional

class HHAnalyzer:
    def __init__(self):
        self.base_url = "https://api.hh.ru/vacancies"
        self.headers = {
            'User-Agent': 'TestApiHH'
        }

    def get_vacancies(self, text: str, area: str = "Москва",  per_page: int = 5, page: int = 0) -> Dict:
        """Получение вакансий по заданным параметрам"""
        params = {
            'text': text,
            'area': self._get_area_id(area),
            'per_page': per_page,
            'page': page,
            'search_field': 'name',
            'only_with_salary': True  # Только вакансии с указанной зарплатой
        }

        response = requests.get(self.base_url, params=params, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def _get_area_id(self, area_name: str) -> int:
        """Получение ID региона по названию"""
        area_mapping = {
            'Москва': 1,
            'Санкт-Петербург': 2,
            'Россия': 113
        }
        return area_mapping.get(area_name, 1)  # По умолчанию Москва

    def parse_salary(self, salary: Dict) -> Optional[float]:
        """Парсинг зарплаты: берем среднее между from и to, или значение если указано одно"""
        if not salary:
            return None

        salary_from = salary.get('from')
        salary_to = salary.get('to')
        currency = salary.get('currency', 'RUR')

        # Конвертируем в рубли если нужно (упрощенно)
        if currency != 'RUR':
            # Здесь можно добавить реальные курсы валют
            return None

        if salary_from and salary_to:
            return (salary_from + salary_to) / 2
        elif salary_from:
            return salary_from
        elif salary_to:
            return salary_to
        return None

    def extract_skills(self, vacancy: Dict) -> List[str]:
        """Извлечение навыков из описания вакансии"""
        skills = []

        # Из ключевых навыков
        key_skills = vacancy.get('key_skills', [])
        for skill in key_skills:
            skills.append(skill.get('name', '').lower().strip())

        # Из описания вакансии (простой парсинг по ключевым словам)
        description = vacancy.get('description', '').lower()

        # Список популярных навыков для IT (можно расширить)
        tech_keywords = [
            'python', 'django', 'flask', 'mysql', 'sql', 'postgresql',
            'linux', 'git', 'javascript', 'html', 'css', 'numpy', 'pytest'
        ]

        for keyword in tech_keywords:
            if keyword in description:
                skills.append(keyword)

        return list(set(skills))  # Удаляем дубликаты
    # исходник max_vacancies: int = 200)
    def analyze_vacancies(self, search_text: str, area: str = "Москва", max_vacancies: int = 10) -> Dict[str, Any]:
        """Основной метод анализа вакансий"""
        print(f"Поиск вакансий: {search_text} в {area}...")

        all_vacancies = []
        all_skills = []
        salaries = []

        # Получаем данные по страницам; исходник per_page=100
        page = 0
        while True:
            data = self.get_vacancies(search_text, area, per_page=10, page=page)
            vacancies = data.get('items', [])

            if not vacancies:
                break

            # Получаем полные данные по каждой вакансии
            for vacancy in vacancies:
                try:
                    # Запрашиваем полную информацию о вакансии
                    vacancy_id = vacancy.get('id')
                    if vacancy_id:
                        vacancy_detail = self.get_vacancy_details(vacancy_id)

                        # Извлекаем зарплату
                        salary = self.parse_salary(vacancy_detail.get('salary'))
                        if salary:
                            salaries.append(salary)

                        # Извлекаем навыки
                        skills = self.extract_skills(vacancy_detail)
                        all_skills.extend(skills)

                        all_vacancies.append(vacancy_detail)

                except Exception as e:
                    print(f"Ошибка при обработке вакансии: {e}")
                    continue

            # Проверяем, нужно ли продолжать
            page += 1
            if len(all_vacancies) >= max_vacancies or page >= data.get('pages', 1):
                break

        # Анализ полученных данных
        total_vacancies = len(all_vacancies)

        # Статистика по зарплатам
        if salaries:
            avg_salary = statistics.mean(salaries)
            min_salary = min(salaries)
            max_salary = max(salaries)
            median_salary = statistics.median(salaries)
        else:
            avg_salary = min_salary = max_salary = median_salary = 0

        # Анализ навыков
        skills_counter = Counter(all_skills)
        top_skills = skills_counter.most_common(20)

        # Собираем все требования
        all_requirements = []
        for vacancy in all_vacancies:
            desc = vacancy.get('description', '')
            snippet = vacancy.get('snippet', {})
            requirement = snippet.get('requirement', '')
            if requirement:
                all_requirements.append(requirement)

        result = {
            'search_parameters': {
                'text': search_text,
                'area': area,
                'total_found': data.get('found', 0) if 'data' in locals() else 0
            },
            'statistics': {
                'total_vacancies_analyzed': total_vacancies,
                'average_salary': round(avg_salary),
                'min_salary': round(min_salary),
                'max_salary': round(max_salary),
                'median_salary': round(median_salary)
            },
            'skills_analysis': {
                'total_unique_skills': len(skills_counter),
                'top_skills': top_skills
            },
            'all_requirements': all_requirements[:10],  # Первые 10 требований
            'sample_vacancies': [
                {
                    'name': v.get('name'),
                    'employer': v.get('employer', {}).get('name'),
                    'experience': v.get('experience', {}).get('name'),
                    'salary': v.get('salary')
                }
                for v in all_vacancies[:3]  # Примеры первых 3 вакансий
            ]
        }

        return result

    def get_vacancy_details(self, vacancy_id: str) -> Dict:
        """Получение детальной информации о вакансии"""
        url = f"{self.base_url}/{vacancy_id}"
        response = requests.get(url, headers=self.headers)
        response.raise_for_status()
        return response.json()

    def print_report(self, analysis_result: Dict):
        """
        Красивый вывод отчета
        """
        print("\n" + "=" * 60)
        print("АНАЛИЗ ВАКАНСИЙ")
        print("=" * 60)

        params = analysis_result['search_parameters']
        print(f"\nПараметры поиска:")
        print(f"  Должность: {params['text']}")
        print(f"  Регион: {params['area']}")
        print(f"  Всего найдено вакансий: {params['total_found']}")

        stats = analysis_result['statistics']
        print(f"\n Статистика:")
        print(f"  Проанализировано вакансий: {stats['total_vacancies_analyzed']}")
        print(f"  Средняя зарплата: {stats['average_salary']:,.0f} руб.")
        print(f"  Медианная зарплата: {stats['median_salary']:,.0f} руб.")
        print(f"  Минимальная зарплата: {stats['min_salary']:,.0f} руб.")
        print(f"  Максимальная зарплата: {stats['max_salary']:,.0f} руб.")

        skills = analysis_result['skills_analysis']
        print(f"\n Анализ навыков:")
        print(f"  Уникальных навыков найдено: {skills['total_unique_skills']}")
        print(f"\n  Топ-10 самых востребованных навыков:")
        for i, (skill, count) in enumerate(skills['top_skills'][:10], 1):
            percentage = (count / stats['total_vacancies_analyzed']) * 100
            print(f"    {i:2}. {skill:30} - {count:3} раз ({percentage:.1f}%)")

        print(f"\n Примеры требований:")
        requirements = analysis_result['all_requirements']
        for i, req in enumerate(requirements[:5], 1):
            print(f"  {i}. {req[:100]}..." if len(req) > 100 else f"  {i}. {req}")

        print(f"\n Примеры вакансий:")
        samples = analysis_result['sample_vacancies']
        for i, vacancy in enumerate(samples, 1):
            salary = vacancy.get('salary', {})
            salary_str = "Не указана"
            if salary:
                salary_from = salary.get('from')
                salary_to = salary.get('to')
                currency = salary.get('currency', 'руб.')

                if salary_from and salary_to:
                    salary_str = f"{salary_from:,.0f} - {salary_to:,.0f} {currency}"
                elif salary_from:
                    salary_str = f"от {salary_from:,.0f} {currency}"
                elif salary_to:
                    salary_str = f"до {salary_to:,.0f} {currency}"

            print(f"  {i}. {vacancy['name']}")
            print(f"     Компания: {vacancy['employer']}")
            print(f"     Опыт: {vacancy['experience']}")
            print(f"     Зарплата: {salary_str}")
            print()


def main():
    """Пример использования системы"""
    # Создаем анализатор
    analyzer = HHAnalyzer()

    # Параметры поиска
    search_text = input("Введите название вакансии (например 'python developer'): ").strip()
    area = input("Введите регион (по умолчанию Москва): ").strip() or "Москва"

    try:
        # Выполняем анализ
        results = analyzer.analyze_vacancies(
            search_text=search_text,
            area=area,
            max_vacancies=5  # Можно увеличить для более точной статистики
        )

        # Выводим отчет
        analyzer.print_report(results)

        # Сохраняем результаты в файл
        with open(f'vacancy_analysis_3.0_{search_text.replace(" ", "_")}.json', 'w',
                  encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        print(f"\n Результаты сохранены в файл: vacancy_analysis_3.0_{search_text.replace(' ', '_')}.json")

    except requests.exceptions.RequestException as e:
        print(f"Ошибка при запросе к API: {e}")
    except Exception as e:
        print(f"Произошла ошибка: {e}")


if __name__ == "__main__":
    main()