from io import StringIO

from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.db.migrations.recorder import MigrationRecorder
from django.test import TestCase, TransactionTestCase
from django.urls import reverse
from django.utils import timezone

from .models import Notification, Publication, Source


class PublicationTests(TestCase):
    def news_data(self, post_id=1, **overrides):
        return {
            "title": "Новая публикация",
            "channel_name": "Новости технологий",
            "source_url": f"https://t.me/technews/{post_id}",
            "body": "Содержание публикации.",
            **overrides,
        }

    def test_category_is_saved_and_visible(self):
        response = self.client.post(
            reverse("news:create"), self.news_data(category="Технологии"),
        )
        self.assertEqual(response.status_code, 303)
        publication = Publication.objects.get()
        self.assertEqual(publication.category, "Технологии")
        self.assertEqual(Notification.objects.get().publication_id, publication.pk)
        for url in (reverse("news:list"), reverse("news:detail", args=[publication.pk])):
            self.assertContains(self.client.get(url), "Категория: Технологии")
        self.assertContains(self.client.get(reverse("news:home")), "v0.0.6")
        self.assertContains(self.client.get(reverse("news:create")), 'name="category"')

    def test_missing_empty_and_whitespace_category_use_default(self):
        for post_id, extra in enumerate(({}, {"category": ""}, {"category": "   "}), 1):
            with self.subTest(extra=extra):
                response = self.client.post(reverse("news:create"), self.news_data(post_id, **extra))
                self.assertEqual(response.status_code, 303)
                self.assertEqual(
                    Publication.objects.get(external_id=post_id).category, "Без категории",
                )
        self.assertEqual(Notification.objects.count(), 3)

    def test_category_length_limit_rejects_without_creating_data(self):
        response = self.client.post(
            reverse("news:create"), self.news_data(category="А" * 81), follow=True,
        )
        self.assertContains(response, "Категория")
        self.assertEqual(Source.objects.count(), 0)
        self.assertEqual(Publication.objects.count(), 0)
        self.assertEqual(Notification.objects.count(), 0)

    def test_duplicate_does_not_change_category_or_create_notification(self):
        self.client.post(reverse("news:create"), self.news_data(category="Наука"))
        response = self.client.post(
            reverse("news:create"), self.news_data(category="Другая категория"), follow=True,
        )
        self.assertContains(response, "Публикация с этой ссылкой уже есть в базе.")
        self.assertEqual(Publication.objects.get().category, "Наука")
        self.assertEqual(Notification.objects.count(), 1)

    def test_category_is_escaped_in_list_and_detail(self):
        category = '<script>alert("test")</script>'
        self.client.post(reverse("news:create"), self.news_data(category=category))
        publication = Publication.objects.get()
        for url in (reverse("news:list"), reverse("news:detail", args=[publication.pk])):
            response = self.client.get(url)
            self.assertNotContains(response, category)
            self.assertContains(response, "&lt;script&gt;")


class PublicationMigrationTests(TransactionTestCase):
    baseline = ("news", "0001_initial")
    latest = ("news", "0002_publication_category")

    def setUp(self):
        super().setUp()
        executor = MigrationExecutor(connection)
        executor.migrate([self.baseline])
        old_apps = executor.loader.project_state([self.baseline]).apps
        source = old_apps.get_model("news", "Source").objects.create(
            title="Старый канал", link="https://t.me/oldnews",
        )
        self.publication = old_apps.get_model("news", "Publication").objects.create(
            source=source, external_id=123, title="Новость версии 0.0.5",
            content_text="Текст до обновления.",
        )
        self.read_at = timezone.now()
        self.notification = old_apps.get_model("news", "Notification").objects.create(
            publication=self.publication, read_at=self.read_at,
        )

    def tearDown(self):
        MigrationExecutor(connection).migrate([self.latest])
        super().tearDown()

    def assert_legacy_data_preserved(self):
        publication = Publication.objects.get(pk=self.publication.pk)
        self.assertEqual(publication.category, "Без категории")
        self.assertEqual(publication.title, self.publication.title)
        self.assertEqual(publication.content_text, self.publication.content_text)
        self.assertEqual(publication.external_id, 123)
        self.assertEqual(publication.source.link, "https://t.me/oldnews")
        self.assertEqual(publication.indexed_at, self.publication.indexed_at)
        notification = Notification.objects.get(pk=self.notification.pk)
        self.assertEqual(notification.publication_id, publication.pk)
        self.assertEqual(notification.created_at, self.notification.created_at)
        self.assertEqual(notification.read_at, self.read_at)
        self.assertEqual(notification.event_type, "publication_created")

    def test_upgrade_with_initial_migration_already_recorded(self):
        call_command("migrate", interactive=False, fake_initial=True, verbosity=0)
        self.assert_legacy_data_preserved()

    def test_upgrade_without_migration_history_and_repeat_start(self):
        # Lab5's schema_editor created tables without recording migration history.
        MigrationRecorder(connection).record_unapplied(*self.baseline)
        output = StringIO()
        call_command("migrate", interactive=False, fake_initial=True, stdout=output)
        self.assertIn("FAKED", output.getvalue())
        self.assert_legacy_data_preserved()

        Publication.objects.filter(pk=self.publication.pk).update(category="Архив")
        call_command("migrate", interactive=False, fake_initial=True, verbosity=0)
        self.assertEqual(Publication.objects.get().category, "Архив")
        self.assertEqual(Notification.objects.count(), 1)
        self.assertEqual(MigrationExecutor(connection).migration_plan([self.latest]), [])

    def test_fresh_database(self):
        MigrationExecutor(connection).migrate([("news", None)])
        call_command("migrate", interactive=False, fake_initial=True, verbosity=0)
        self.assertEqual(Source.objects.count(), 0)
        self.assertEqual(Publication.objects.count(), 0)
        self.assertEqual(Notification.objects.count(), 0)
        self.assertEqual(MigrationExecutor(connection).migration_plan([self.latest]), [])
