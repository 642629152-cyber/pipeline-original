# crm/models.py
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Contact(models.Model):
    PLATFORM_CHOICES = [
        ("instagram", "Instagram"),
        ("linkedin", "LinkedIn"),
        ("x", "X / Twitter"),
        ("facebook", "Facebook"),
        ("tiktok", "TikTok"),
        ("youtube", "YouTube"),
        ("threads", "Threads"),
        ("reddit", "Reddit"),
        ("email", _("Email")),
        ("referral", _("Referral")),
        ("other", _("Other")),
    ]

    STATUS_CHOICES = [
        ("new", _("New")),
        ("contacted", _("Contacted")),
        ("replied", _("Replied")),
        ("in_conversation", _("In conversation")),
        ("converted", _("Converted")),
        ("dead", _("Dead / No interest")),
    ]

    name = models.CharField(verbose_name=_("name"), max_length=150)
    platform = models.CharField(
        verbose_name=_("platform"),
        max_length=20,
        choices=PLATFORM_CHOICES,
        default="linkedin",
        help_text=_("Where you found them"),
    )
    social_handle = models.CharField(
        verbose_name=_("social handle"),
        max_length=150, blank=True, help_text=_("Their @username on that platform")
    )
    profile_url = models.URLField(verbose_name=_("profile url"), blank=True, help_text=_("Link to their profile"))
    email = models.EmailField(verbose_name=_("email"), blank=True)
    status = models.CharField(verbose_name=_("status"), max_length=20, choices=STATUS_CHOICES, default="new")
    business = models.CharField(
        verbose_name=_("business"),
        max_length=100,
        blank=True,
        help_text=_("Which of your businesses or projects this contact relates to"),
    )
    tags = models.CharField(
        verbose_name=_("tags"),
        max_length=255, blank=True, help_text=_("Comma-separated, e.g. coach, warm lead")
    )
    notes = models.TextField(verbose_name=_("notes"), blank=True)

    follow_up_date = models.DateField(
        verbose_name=_("follow up date"),
        null=True, blank=True, help_text=_("When to follow up next")
    )
    follow_up_1_done = models.BooleanField(_("Follow-up 1 done"), default=False)
    follow_up_2_done = models.BooleanField(_("Follow-up 2 done"), default=False)
    follow_up_3_done = models.BooleanField(_("Follow-up 3 done"), default=False)

    joined_email_list = models.BooleanField(
        _("Joined email list"),
        default=False,
        help_text=_("Signed up for the email list"),
    )
    made_purchase = models.BooleanField(
        verbose_name=_("made purchase"),
        default=False, help_text=_("This contact has bought something")
    )
    revenue = models.DecimalField(
        verbose_name=_("revenue"),
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text=_("Total amount this contact has paid"),
    )

    next_touch_date = models.DateField(
        verbose_name=_("next touch date"),
        null=True,
        blank=True,
        help_text=_("Post-sale check-in reminder (thank-you, how's it going, re-offer)"),
    )
    next_touch_note = models.CharField(
        verbose_name=_("next touch note"),
        max_length=255, blank=True, help_text=_("What the next check-in is for")
    )

    dead_reason = models.CharField(
        verbose_name=_("dead reason"),
        max_length=255,
        blank=True,
        help_text=_("Why this went dead (required when status is Dead)"),
    )

    created_at = models.DateTimeField(verbose_name=_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("contact")
        verbose_name_plural = _("contacts")
        ordering = ["-updated_at"]

    def __str__(self):
        return self.name

    @property
    def follow_ups_complete(self):
        return self.follow_up_1_done and self.follow_up_2_done and self.follow_up_3_done

    @property
    def current_stage(self):
        """Next incomplete follow-up stage (1, 2 or 3), or None if all done."""
        if not self.follow_up_1_done:
            return 1
        if not self.follow_up_2_done:
            return 2
        if not self.follow_up_3_done:
            return 3
        return None

    @property
    def follow_up_overdue(self):
        if self.follow_up_date and not self.follow_ups_complete:
            return self.follow_up_date < timezone.localdate()
        return False

    @property
    def tag_list(self):
        return [t.strip() for t in self.tags.split(",") if t.strip()]


class FollowUpTemplate(models.Model):
    STAGE_CHOICES = [(1, _("Follow-up 1")), (2, _("Follow-up 2")), (3, _("Follow-up 3"))]

    stage = models.PositiveSmallIntegerField(verbose_name=_("stage"), choices=STAGE_CHOICES, unique=True)
    message = models.TextField(verbose_name=_("message"), help_text=_("Reusable message for this follow-up stage"))

    class Meta:
        verbose_name = _("follow up template")
        verbose_name_plural = _("follow up templates")
        ordering = ["stage"]

    def __str__(self):
        return self.get_stage_display()


class Interaction(models.Model):
    CHANNEL_CHOICES = [
        ("dm", _("Direct message")),
        ("comment", _("Comment")),
        ("email", _("Email")),
        ("call", _("Call")),
        ("meeting", _("Meeting")),
        ("other", _("Other")),
    ]

    DIRECTION_CHOICES = [
        ("outbound", _("I reached out")),
        ("inbound", _("They reached out")),
    ]

    contact = models.ForeignKey(
        Contact, verbose_name=_("contact"), on_delete=models.CASCADE, related_name="interactions"
    )
    date = models.DateField(verbose_name=_("date"), default=timezone.localdate)
    channel = models.CharField(verbose_name=_("channel"), max_length=20, choices=CHANNEL_CHOICES, default="dm")
    direction = models.CharField(
        verbose_name=_("direction"),
        max_length=20, choices=DIRECTION_CHOICES, default="outbound"
    )
    message = models.TextField(verbose_name=_("message"), help_text=_("What was said"))
    image = models.ImageField(
        verbose_name=_("image"),
        upload_to="crm/interactions/",
        blank=True,
        null=True,
        help_text=_("Optional screenshot (e.g. of a comment or DM)"),
    )
    created_at = models.DateTimeField(verbose_name=_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("interaction")
        verbose_name_plural = _("interactions")
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.get_direction_display()} – {self.contact.name} ({self.date})"


def _recalc_contact_totals(contact):
    """Keep Contact.made_purchase/revenue as the sum of its logged purchases,
    so the dashboard totals stay correct whether a purchase was typed in
    manually or imported from another system."""
    total = contact.purchases.aggregate(total=models.Sum("amount"))["total"] or 0
    contact.made_purchase = total > 0
    contact.revenue = total
    contact.save(update_fields=["made_purchase", "revenue"])


class Purchase(models.Model):
    SOURCE_CHOICES = [
        ("manual", _("Manual entry")),
        ("import", _("Imported")),
    ]

    contact = models.ForeignKey(
        Contact, verbose_name=_("contact"), on_delete=models.CASCADE, related_name="purchases"
    )
    product = models.CharField(verbose_name=_("product"), max_length=200)
    amount = models.DecimalField(verbose_name=_("amount"), max_digits=10, decimal_places=2)
    date = models.DateField(verbose_name=_("date"), default=timezone.localdate)
    source = models.CharField(verbose_name=_("source"), max_length=20, choices=SOURCE_CHOICES, default="manual")
    external_order_id = models.CharField(
        verbose_name=_("external order id"),
        max_length=100,
        null=True,
        blank=True,
        unique=True,
        help_text=_("Order id from the system it was imported from, used to avoid importing the same order twice"),
    )
    notes = models.CharField(verbose_name=_("notes"), max_length=255, blank=True)

    created_at = models.DateTimeField(verbose_name=_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("purchase")
        verbose_name_plural = _("purchases")
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.product} – {self.contact.name} ({self.date})"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        _recalc_contact_totals(self.contact)

    def delete(self, *args, **kwargs):
        contact = self.contact
        super().delete(*args, **kwargs)
        _recalc_contact_totals(contact)


class Activity(models.Model):
    """System-written history for a contact.

    Unlike Interaction (what you said to them) and Purchase (what they
    bought), this exists purely so the contact timeline can show status
    changes, stage completions, and check-ins alongside those — one merged
    feed instead of three things you have to mentally stitch together.
    Never edited by a user; only ever created by the view that made the
    change, via log_activity() below.
    """

    TYPE_CHOICES = [
        ("contact_created", _("Contact created")),
        ("status_changed", _("Status changed")),
        ("stage_completed", _("Follow-up stage updated")),
        ("check_in_done", _("Check-in done")),
        ("purchase_logged", _("Purchase logged")),
    ]

    contact = models.ForeignKey(
        Contact, verbose_name=_("contact"), on_delete=models.CASCADE, related_name="activities"
    )
    activity_type = models.CharField(verbose_name=_("activity type"), max_length=30, choices=TYPE_CHOICES)
    content = models.CharField(verbose_name=_("content"), max_length=255, blank=True)
    created_at = models.DateTimeField(verbose_name=_("created at"), auto_now_add=True)

    class Meta:
        verbose_name = _("activity")
        verbose_name_plural = _("activities")
        ordering = ["-created_at"]
        verbose_name_plural = "activities"

    def __str__(self):
        return f"{self.get_activity_type_display()} – {self.contact.name}"


def log_activity(contact, activity_type, content=""):
    return Activity.objects.create(
        contact=contact, activity_type=activity_type, content=content
    )


class SearchProfile(models.Model):
    """Who to look for, per business, when prospecting for new contacts.

    Read by the MCP server's get_search_profile tool so a connected Claude
    searches for prospects against the owner's own description of the ideal
    customer instead of improvising one.
    """

    business = models.CharField(
        verbose_name=_("business"),
        max_length=100,
        unique=True,
        help_text=_("Which of your businesses or projects this profile searches for"),
    )
    website = models.URLField(verbose_name=_("website"), blank=True)
    audience_description = models.TextField(
        verbose_name=_("audience description"),
        blank=True, help_text=_("Who the ideal prospect is, in plain words")
    )
    keywords = models.TextField(
        verbose_name=_("keywords"),
        blank=True,
        help_text=(
            _("Comma-separated signal phrases, e.g. freelance designer, "
            "sick of spreadsheets, alternative to <competitor>")
        ),
    )

    created_at = models.DateTimeField(verbose_name=_("created at"), auto_now_add=True)
    updated_at = models.DateTimeField(verbose_name=_("updated at"), auto_now=True)

    class Meta:
        verbose_name = _("search profile")
        verbose_name_plural = _("search profiles")
        ordering = ["business"]

    def __str__(self):
        return self.business

    @property
    def keyword_list(self):
        return [k.strip() for k in self.keywords.split(",") if k.strip()]
