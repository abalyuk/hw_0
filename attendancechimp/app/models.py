"""
models.py: Data model for AttendanceChimp.

Instructors create courses and lectures. Each lecture has a QR code.
Students upload a photo of the QR code to record attendance.
"""

from django.db import models
from django.utils import timezone
from datetime import datetime
import zoneinfo
from django.contrib.auth.models import User
from PIL import Image
from pyzbar import pyzbar


class InstructorProfile(models.Model):
    """
    Input: user (a Django User)

    Creates the InstructorProfile table. Each instructor is linked to exactly one User.

    Output: an InstructorProfile row
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE)


class StudentProfile(models.Model):
    """
    Input: user (a Django User)

    Creates the StudentProfile table. Each student is linked to exactly one User.

    Output: a StudentProfile row
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE)


class Course(models.Model):
    """
    Input: name (string), instructor (InstructorProfile), schedule (string, e.g. "MWF 10:30-11:20")

    Creates the Course table. Each course has one instructor.

    Output: a Course row
    """
    course = models.CharField(max_length=100)
    instructor = models.ForeignKey(InstructorProfile, on_delete=models.CASCADE)
    mon = models.BooleanField()
    tue = models.BooleanField()
    wed = models.BooleanField()
    thu = models.BooleanField()
    fri = models.BooleanField()
    start_time = models.CharField(max_length=5)
    end_time = models.CharField(max_length=5)


class Enrollment(models.Model):
    """
    Input: student (StudentProfile), course (Course)

    Creates the Enrollment table. Links students to courses (many-to-many).

    Output: an Enrollment row
    """
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)


class Lecture(models.Model):
    """
    Input: course (Course), date (datetime), qr_code (string)

    Creates the Lecture table. Each lecture belongs to one course and has a unique QR code.

    Output: a Lecture row
    """
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    date = models.DateTimeField()
    qr_code = models.CharField(max_length=100, unique=True)


class QRCodeUpload(models.Model):
    """
    Input: student (StudentProfile), lecture (Lecture or None), image (file)

    Creates the QRCodeUpload table. Stores a student's QR code photo and the upload time.
    The lecture is set to NULL if that lecture is deleted.

    Output: a QRCodeUpload row
    """
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE)
    lecture = models.ForeignKey(Lecture, on_delete=models.SET_NULL, null=True)
    image = models.FileField(upload_to="uploads/")
    uploaded_at = models.DateTimeField(default=timezone.now)


def is_instructor(user):
    """
    Input: user (a Django User)

    Checks if the user has an InstructorProfile.

    Output: True or False
    """
    return InstructorProfile.objects.filter(user=user).count() > 0


def is_student(user):
    """
    Input: user (a Django User)

    Checks if the user has a StudentProfile.

    Output: True or False
    """
    return StudentProfile.objects.filter(user=user).count() > 0


def getUploadsForCourse(course):
    """
    Input: course (course number, e.g. "DATA13600")

    Finds the course's uploads made on a meeting day during class time, in Chicago time.

    Output: a list of QRCodeUpload rows
    """
    courses = Course.objects.filter(course=course)
    if courses.count() == 0:
        return []
    c = courses[0]
    days = [c.mon, c.tue, c.wed, c.thu, c.fri, False, False]
    start = datetime.strptime(c.start_time, "%H:%M").time()
    end = datetime.strptime(c.end_time, "%H:%M").time()
    valid = []
    for upload in QRCodeUpload.objects.filter(lecture__course=c):
        local = upload.uploaded_at.astimezone(zoneinfo.ZoneInfo("America/Chicago"))
        if days[local.weekday()] and start <= local.time() <= end:
            valid.append(upload)
    return valid

def decodeQR(image):
    """
    Input: image (an uploaded image file, or a file opened with open(path, "rb"))

    Reads the QR code in the image.

    Output: the QR code's text as a string, or None if there is no readable QR code
    """
    try:
        codes = pyzbar.decode(Image.open(image))
    except Exception:
        return None
    if len(codes) == 0:
        return None
    return codes[0].data.decode("utf-8")