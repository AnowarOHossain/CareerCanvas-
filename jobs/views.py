from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.core.paginator import Paginator
from django.contrib import messages
from django.db.models import Q
from .models import Job, Application
from .ai_utils import get_job_recommendations
import json

def home(request):
    query = request.GET.get('search_query', '').strip()

    if query:
        jobs_list = Job.objects.filter(
            Q(title__icontains=query) |
            Q(company__icontains=query) |
            Q(location__icontains=query) |
            Q(description__icontains=query) |
            Q(requirements__icontains=query)
        ).order_by('-posted_date')
    else:
        jobs_list = Job.objects.all().order_by('-posted_date')

    paginator = Paginator(jobs_list, 6)  # 6 jobs per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    recommendations = []
    if query:
        job_data = [
            {
                "id": job.id,
                "title": job.title,
                "description": job.description,
                "company": job.company,
                "requirements": job.requirements,
                "location": job.location,
                "salary": job.salary
            } for job in jobs_list
         ]
        try:
            recs = get_job_recommendations(query, job_data)
            recommendations = [
                {
                    "id": rec["id"],
                    "title": next(job.title for job in jobs_list if job.id == rec["id"]),
                    "company": next(job.company for job in jobs_list if job.id == rec["id"]),
                    "location": next(job.location for job in jobs_list if job.id == rec["id"]),
                    "description": next(job.description for job in jobs_list if job.id == rec["id"]),
                    "requirements": next(job.requirements for job in jobs_list if job.id == rec["id"]),
                    "salary": next(job.salary for job in jobs_list if job.id == rec["id"]),
             
                    "score": rec["score"]
                }
                for rec in recs if "id" in rec and "score" in rec
            ]
        except json.JSONDecodeError as e:
            messages.error(request, "Error processing AI recommendations. Please try again.")
            print(f"JSON decode error: {e}")
        except Exception as e:
            messages.error(request, "An error occurred with the AI search. Please try again.")
            print(f"AI recommendation error: {e}")

    context = {
        'page_obj': page_obj,
        'recommendations': recommendations,
        'query': query,
    }

    return render(request, 'index.html', context)

def job_detail(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    return render(request, 'job_detail.html', {'job': job})


@login_required
def apply_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    if request.method == 'POST':
        cover_letter = request.POST.get('cover_letter')
        Application.objects.create(job=job, applicant=request.user, cover_letter=cover_letter)
        messages.success(request, 'Application submitted successfully!')
        return redirect('job_detail', job_id=job.id)
    return redirect('job_detail', job_id=job.id)


@login_required
def job_create(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        company = request.POST.get('company')
        location = request.POST.get('location')
        salary = request.POST.get('salary')
        description = request.POST.get('description')
        requirements = request.POST.get('requirements')  # Added requirements field

        Job.objects.create(
            title=title,
            company=company,
            location=location,
            salary=salary,
            description=description,
            requirements=requirements,
            employer=request.user
        )
        messages.success(request, 'Job posted successfully!')
        return redirect('home')

    return render(request, 'job_create.html')


def register(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Registration successful! You are now logged in.')
            return redirect('home')
        else:
            messages.error(request, 'Registration failed. Please correct the errors below.')
    else:
        form = UserCreationForm()
    return render(request, 'register.html', {'form': form})
