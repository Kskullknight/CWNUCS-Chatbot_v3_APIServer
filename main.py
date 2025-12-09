import uvicorn

uvicorn.run(
    app="app.main:app",
    host='0.0.0.0',
    port=55557,
)