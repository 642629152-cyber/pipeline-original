# research/models.py
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

class CompetitorAd(models.Model):
    """A competitor ad pulled from an ad library (Meta/Google/LinkedIn), for
    studying angles and messaging. No one to contact here -- this is market
    research, not a lead."""

    PLATFORM_CHOICES = [
        ("meta", "Meta (Facebook/Instagram)"),
        ("google", "Google"),
        ("linkedin", "LinkedIn"),
        ("other", _("Other")),
    ]

    business = models.CharField(
        verbose_name=_("business"),
        max_length=100,
        help_text=_("Which of your businesses or projects this competitor overlaps with"),
    )
    platform = models.CharField(verbose_name=_("platform"), max_length=20, choices=PLATFORM_CHOICES, default="meta")
    competitor_name = models.CharField(verbose_name=_("competitor name"), max_length=150)
    headline = models.CharField(verbose_name=_("headline"), max_length=255, blank=True)
    angle = models.TextField(verbose_name=_("angle"), help_text=_("The messaging angle/positioning this ad uses"))
    ad_copy = models.TextField(verbose_name=_("ad copy"), blank=True, help_text=_("Full ad copy, if captured"))
    link = models.URLField(verbose_name=_("link"), blank=True, help_text=_("Link to the ad or a screenshot"))
    date_pulled = models.DateField(verbose_name=_("date pulled"), default=timezone.localdate)
    notes = models.TextField(verbose_name=_("notes"), blank=True)

    created_at = models.DateTimeField(verbose_name=_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("competitor ad")
        verbose_name_plural = _("competitor ads")
        ordering = ["-date_pulled", "-created_at"]

    def __str__(self):
        return f"{self.competitor_name} - {self.headline or self.angle[:40]}"


class Keyword(models.Model):
    """A search term surfaced by keyword/SERP research: how hard it is to
    rank for, and who currently owns that ranking."""

    business = models.CharField(
        verbose_name=_("business"),
        max_length=100,
        help_text=_("Which of your businesses or projects this keyword research is for"),
    )
    term = models.CharField(verbose_name=_("term"), max_length=255)
    difficulty_score = models.PositiveIntegerField(
        verbose_name=_("difficulty score"),
        null=True, blank=True, help_text=_("Keyword difficulty, 0-100")
    )
    search_volume = models.PositiveIntegerField(verbose_name=_("search volume"), null=True, blank=True)
    top_ranking_domain = models.CharField(
        verbose_name=_("top ranking domain"),
        max_length=255, blank=True, help_text=_("Who currently ranks for this term")
    )
    notes = models.TextField(verbose_name=_("notes"), blank=True)

    created_at = models.DateTimeField(verbose_name=_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("keyword")
        verbose_name_plural = _("keywords")
        ordering = ["business", "term"]
        constraints = [
            models.UniqueConstraint(
                fields=["business", "term"], name="unique_keyword_per_business"
            )
        ]

    def __str__(self):
        return f"{self.term} ({self.business})"


class PainTheme(models.Model):
    """An aggregated complaint/pain theme synthesized from reviews and forum
    threads (Trustpilot, G2, Reddit, app stores, ...). Represents a pattern
    across many people, not one person to contact."""

    business = models.CharField(
        verbose_name=_("business"),
        max_length=100,
        help_text=_("Which of your businesses or projects this pain theme is relevant to"),
    )
    theme = models.CharField(verbose_name=_("theme"), max_length=255, help_text=_("Short label for the theme"))
    description = models.TextField(verbose_name=_("description"), blank=True, help_text=_("Synthesized summary of the theme"))
    quote_count = models.PositiveIntegerField(
        verbose_name=_("quote count"),
        default=0, help_text=_("How many supporting quotes were found")
    )
    source_breakdown = models.CharField(
        verbose_name=_("source breakdown"),
        max_length=255,
        blank=True,
        help_text=_("e.g. 'Reddit: 5, Trustpilot: 3, G2: 2'"),
    )
    example_quotes = models.TextField(
        verbose_name=_("example quotes"),
        blank=True, help_text=_("Representative quotes, with source links")
    )

    created_at = models.DateTimeField(verbose_name=_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("pain theme")
        verbose_name_plural = _("pain themes")
        ordering = ["business", "-quote_count"]
        constraints = [
            models.UniqueConstraint(
                fields=["business", "theme"], name="unique_pain_theme_per_business"
            )
        ]

    def __str__(self):
        return f"{self.theme} ({self.business})"
